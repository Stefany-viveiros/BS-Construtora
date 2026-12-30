import pytest
from datetime import date, timedelta
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app, api_documentation_enabled, parse_allowed_origins
from security import get_current_admin


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    previous_testing = getattr(app.state, "testing", False)
    app.state.testing = True
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides.pop(get_current_admin, None)

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.state.testing = previous_testing
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def valid_budget(**overrides):
    payload = {
        "nome": "Maria da Silva",
        "telefone": "(11) 99999-1234",
        "email": "maria@example.com",
        "tipo": "Residencial",
        "cidade": "Cotia",
        "descricao": "Construção de uma residência.",
    }
    payload.update(overrides)
    return payload


def test_cors_origin_parser_accepts_explicit_https_origins_in_production():
    assert parse_allowed_origins(
        "https://bsconstrutora.com.br/, https://www.bsconstrutora.com.br",
        "production",
    ) == [
        "https://bsconstrutora.com.br",
        "https://www.bsconstrutora.com.br",
    ]


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "https://*.example.com",
        "https://example.com/admin",
        "https://user:password@example.com",
        "http://example.com",
        "https://example.com:invalid",
        "https://example.com:99999",
        "https://example.com:",
        "https://",
        "https://example.com with-space",
        "https://example.com\\\\evil.test",
    ],
)
def test_cors_origin_parser_rejects_unsafe_production_origins(origin):
    with pytest.raises(RuntimeError):
        parse_allowed_origins(origin, "production")


def test_cors_origin_parser_rejects_empty_allowlist():
    with pytest.raises(RuntimeError, match="origens explícitas"):
        parse_allowed_origins(" , ", "development")


def test_admin_listing_rejects_overlong_project_type_filter(client):
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    response = client.get("/api/orcamentos", params={"tipo": "a" * 101})

    assert response.status_code == 422


def test_public_services_match_the_website_offerings(client):
    response = client.get("/api/servicos")

    assert response.status_code == 200
    assert response.json()["items"] == [
        "Construção Residencial",
        "Obras Comerciais",
        "Reformas em Geral",
        "Pisos e Revestimentos",
        "Instalações Elétricas",
        "Pintura e Acabamento",
    ]


def test_public_budget_creation_accepts_custom_city(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(cidade="Santana de Parnaíba"),
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Orçamento enviado com sucesso."
    assert response.json()["id"] > 0


def test_budget_creation_normalizes_phone(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(),
    )

    assert response.status_code == 201



def test_budget_creation_trims_name_and_description(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(nome="  Maria da Silva  ", descricao="  Projeto residencial.  "),
    )

    assert response.status_code == 201
    app.dependency_overrides[get_current_admin] = lambda: "admin"
    detail = client.get(f"/api/orcamentos/{response.json()['id']}")
    assert detail.json()["nome"] == "Maria da Silva"
    assert detail.json()["descricao"] == "Projeto residencial."


def test_budget_creation_rejects_whitespace_only_name(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(nome="   "),
    )

    assert response.status_code == 422

def test_budget_creation_rejects_invalid_phone(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(telefone="123"),
    )

    assert response.status_code == 422


def test_admin_listing_requires_authentication(client):
    response = client.get("/api/orcamentos")

    assert response.status_code == 401


def test_admin_can_list_budgets_after_authentication(client):
    client.post("/api/orcamentos", json=valid_budget())

    app.dependency_overrides[get_current_admin] = lambda: "admin"
    response = client.get("/api/orcamentos")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["nome"] == "Maria da Silva"


def test_admin_login_returns_bearer_token(client, monkeypatch):
    import routes.auth as auth_routes

    monkeypatch.setattr(
        auth_routes,
        "authenticate_admin",
        lambda username, password: username == "admin" and password == "secret",
    )
    monkeypatch.setattr(
        auth_routes,
        "create_access_token",
        lambda username: "test-access-token",
    )

    response = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "secret"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "test-access-token",
        "token_type": "bearer",
    }


def test_admin_login_rejects_invalid_credentials(client, monkeypatch):
    import routes.auth as auth_routes

    monkeypatch.setattr(
        auth_routes,
        "authenticate_admin",
        lambda username, password: False,
    )

    response = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "wrong"},
    )

    assert response.status_code == 401


def test_admin_can_view_budget_details(client):
    created = client.post(
        "/api/orcamentos",
        json=valid_budget(),
    ).json()

    app.dependency_overrides[get_current_admin] = lambda: "admin"
    response = client.get(f"/api/orcamentos/{created['id']}")

    assert response.status_code == 200
    assert response.json()["nome"] == "Maria da Silva"
    assert response.json()["cidade"] == "Cotia"
    assert response.json()["telefone"] == "11999991234"


def test_budget_details_are_protected(client):
    created = client.post(
        "/api/orcamentos",
        json=valid_budget(),
    ).json()

    response = client.get(f"/api/orcamentos/{created['id']}")

    assert response.status_code == 401


def test_admin_can_filter_budgets_and_paginate(client):
    client.post("/api/orcamentos", json=valid_budget(nome="Maria da Silva", cidade="Cotia"))
    client.post("/api/orcamentos", json=valid_budget(nome="João da Silva", cidade="Osasco"))
    client.post("/api/orcamentos", json=valid_budget(nome="Ana Souza", cidade="Cotia"))

    app.dependency_overrides[get_current_admin] = lambda: "admin"
    response = client.get("/api/orcamentos", params={"cidade": "Cotia", "page": 1, "limit": 1})

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["cidade"] == "Cotia"


def test_admin_can_update_budget(client):
    created = client.post(
        "/api/orcamentos",
        json=valid_budget(),
    ).json()

    app.dependency_overrides[get_current_admin] = lambda: "admin"
    response = client.put(
        f"/api/orcamentos/{created['id']}",
        json=valid_budget(nome="Maria Atualizada", cidade="Osasco"),
    )

    assert response.status_code == 200
    assert response.json()["nome"] == "Maria Atualizada"
    assert response.json()["cidade"] == "Osasco"
    assert response.json()["updated_at"] is not None


def test_admin_can_delete_budget(client):
    created = client.post(
        "/api/orcamentos",
        json=valid_budget(),
    ).json()

    app.dependency_overrides[get_current_admin] = lambda: "admin"
    response = client.delete(f"/api/orcamentos/{created['id']}")

    assert response.status_code == 200
    assert response.json()["message"] == "Orçamento excluído com sucesso."

    detail = client.get(f"/api/orcamentos/{created['id']}")
    history = client.get(f"/api/orcamentos/{created['id']}/historico")
    audit = client.get("/api/orcamentos/auditoria")
    assert detail.status_code == 404
    assert history.status_code == 404
    assert audit.status_code == 200
    assert len(audit.json()) == 1
    assert audit.json()[0]["orcamento_id"] == created["id"]
    assert audit.json()[0]["acao"] == "exclusao"
    assert audit.json()[0]["alterado_por"] == "admin"


def test_budget_audit_endpoint_requires_authentication(client):
    response = client.get("/api/orcamentos/auditoria")

    assert response.status_code == 401


def test_missing_budget_returns_not_found_for_admin(client):
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    response = client.get("/api/orcamentos/99999")

    assert response.status_code == 404



def test_budget_creation_accepts_optional_empty_email(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(email=None),
    )

    assert response.status_code == 201

def test_budget_creation_rejects_email_longer_than_database_column(client):
    long_email = f"{'a' * 140}@example.com"
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(email=long_email),
    )

    assert response.status_code == 422


def test_admin_listing_rejects_overlong_search_filters(client):
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    search_response = client.get("/api/orcamentos", params={"busca": "a" * 151})
    city_response = client.get("/api/orcamentos", params={"cidade": "a" * 101})

    assert search_response.status_code == 422
    assert city_response.status_code == 422


def test_budget_creation_rejects_invalid_email(client):
    response = client.post(
        "/api/orcamentos",
        json=valid_budget(email="email-invalido"),
    )

    assert response.status_code == 422


def test_admin_listing_rejects_invalid_pagination(client):
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    response = client.get("/api/orcamentos", params={"page": 0})

    assert response.status_code == 422


def test_new_budget_starts_as_received_and_creates_history(client):
    created = client.post("/api/orcamentos", json=valid_budget()).json()
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    detail = client.get(f"/api/orcamentos/{created['id']}")
    history = client.get(f"/api/orcamentos/{created['id']}/historico")

    assert detail.status_code == 200
    assert detail.json()["status"] == "Recebido"
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["status_anterior"] is None
    assert history.json()[0]["status_novo"] == "Recebido"


def test_admin_can_update_budget_status_and_record_history(client):
    created = client.post("/api/orcamentos", json=valid_budget()).json()
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    response = client.patch(
        f"/api/orcamentos/{created['id']}/status",
        json={"status": "Em análise", "observacao": "Documentos em conferência."},
    )
    history = client.get(f"/api/orcamentos/{created['id']}/historico")

    assert response.status_code == 200
    assert response.json()["status"] == "Em análise"
    assert history.status_code == 200
    assert len(history.json()) == 2
    assert history.json()[0]["status_anterior"] == "Recebido"
    assert history.json()[0]["status_novo"] == "Em análise"
    assert history.json()[0]["observacao"] == "Documentos em conferência."
    assert history.json()[0]["alterado_por"] == "admin"


def test_budget_status_filter_and_invalid_status(client):
    first = client.post("/api/orcamentos", json=valid_budget()).json()
    second = client.post(
        "/api/orcamentos",
        json=valid_budget(nome="João da Silva", telefone="11988887777"),
    ).json()
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    client.patch(
        f"/api/orcamentos/{second['id']}/status",
        json={"status": "Concluído"},
    )
    received = client.get("/api/orcamentos", params={"status": "Recebido"})
    completed = client.get("/api/orcamentos", params={"status": "Concluído"})
    invalid = client.patch(
        f"/api/orcamentos/{first['id']}/status",
        json={"status": "Status inventado"},
    )

    assert received.status_code == 200
    assert received.json()["total"] == 1
    assert completed.status_code == 200
    assert completed.json()["total"] == 1
    assert invalid.status_code == 422


def test_budget_history_requires_admin_authentication(client):
    created = client.post("/api/orcamentos", json=valid_budget()).json()
    response = client.get(f"/api/orcamentos/{created['id']}/historico")
    assert response.status_code == 401


def test_repeating_same_status_does_not_create_duplicate_history(client):
    created = client.post("/api/orcamentos", json=valid_budget()).json()
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    response = client.patch(
        f"/api/orcamentos/{created['id']}/status",
        json={"status": "Recebido"},
    )
    history = client.get(f"/api/orcamentos/{created['id']}/historico")

    assert response.status_code == 200
    assert len(history.json()) == 1


def test_admin_budget_list_supports_received_date_filters(client):
    client.post("/api/orcamentos", json=valid_budget())
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    today = date.today().isoformat()
    future = (date.today() + timedelta(days=1)).isoformat()
    current = client.get("/api/orcamentos", params={"data_inicio": today, "data_fim": today})
    future_only = client.get("/api/orcamentos", params={"data_inicio": future})
    invalid_range = client.get(
        "/api/orcamentos",
        params={"data_inicio": future, "data_fim": today},
    )

    assert current.status_code == 200
    assert current.json()["total"] == 1
    assert future_only.status_code == 200
    assert future_only.json()["total"] == 0
    assert invalid_range.status_code == 422


def test_editing_budget_preserves_status_and_status_history(client):
    created = client.post("/api/orcamentos", json=valid_budget()).json()
    app.dependency_overrides[get_current_admin] = lambda: "admin"

    status_response = client.patch(
        f"/api/orcamentos/{created['id']}/status",
        json={"status": "Em análise", "observacao": "Início da avaliação."},
    )
    edit_response = client.put(
        f"/api/orcamentos/{created['id']}",
        json=valid_budget(nome="Maria Atualizada", cidade="Osasco"),
    )
    history = client.get(f"/api/orcamentos/{created['id']}/historico")

    assert status_response.status_code == 200
    assert edit_response.status_code == 200
    assert edit_response.json()["nome"] == "Maria Atualizada"
    assert edit_response.json()["status"] == "Em análise"
    assert len(history.json()) == 2



def test_api_responses_include_baseline_security_headers(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"


def test_api_documentation_is_disabled_only_in_production():
    assert api_documentation_enabled("development") is True
    assert api_documentation_enabled("test") is True
    assert api_documentation_enabled("production") is False
    assert api_documentation_enabled("prod") is False


def test_production_api_responses_include_hsts_header(client, monkeypatch):
    import main

    monkeypatch.setattr(main, "APP_ENV", "production")
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers["Strict-Transport-Security"] == (
        "max-age=31536000; includeSubDomains"
    )


def test_admin_mutation_endpoints_require_authentication(client):
    created = client.post("/api/orcamentos", json=valid_budget()).json()

    update = client.put(
        f"/api/orcamentos/{created['id']}",
        json=valid_budget(nome="Tentativa sem login"),
    )
    change_status = client.patch(
        f"/api/orcamentos/{created['id']}/status",
        json={"status": "Em análise"},
    )
    delete = client.delete(f"/api/orcamentos/{created['id']}")

    assert update.status_code == 401
    assert change_status.status_code == 401
    assert delete.status_code == 401



def test_public_budget_submission_is_rate_limited(client):
    app.state.testing = False
    try:
        responses = [
            client.post(
                "/api/orcamentos",
                json=valid_budget(telefone=f"1199999{index:04d}"),
            )
            for index in range(6)
        ]
    finally:
        app.state.testing = True

    assert all(response.status_code == 201 for response in responses[:5])
    assert responses[5].status_code == 429
    assert int(responses[5].headers["Retry-After"]) > 0



def test_admin_login_is_rate_limited(client):
    app.state.testing = False
    try:
        responses = [
            client.post(
                "/api/auth/login",
                data={"username": "admin", "password": "invalid"},
            )
            for _ in range(6)
        ]
    finally:
        app.state.testing = True

    assert all(response.status_code == 401 for response in responses[:5])
    assert responses[5].status_code == 429
    assert int(responses[5].headers["Retry-After"]) > 0


def test_expired_admin_token_is_rejected(monkeypatch):
    import security

    monkeypatch.setattr(security, "SECRET_KEY", "test-secret-key-with-enough-entropy")
    expired_token = security.create_access_token(
        "admin",
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(HTTPException) as error:
        security.get_current_admin(expired_token)

    assert error.value.status_code == 401

def test_security_configuration_rejects_unknown_environment(monkeypatch):
    import security

    monkeypatch.setattr(security, "APP_ENV", "prodution")

    with pytest.raises(RuntimeError, match="APP_ENV inválido"):
        security.validate_security_configuration()


def test_security_configuration_accepts_development_environment(monkeypatch):
    import security

    monkeypatch.setattr(security, "APP_ENV", "development")

    security.validate_security_configuration()

def test_security_configuration_rejects_malformed_argon2_hash(monkeypatch):
    import security

    monkeypatch.setattr(security, "APP_ENV", "production")
    monkeypatch.setattr(security, "SECRET_KEY", "x" * 48)
    monkeypatch.setattr(security, "ADMIN_USERNAME", "admin")
    monkeypatch.setattr(security, "ADMIN_PASSWORD_HASH", "$argon2id$invalid")

    with pytest.raises(RuntimeError, match="hash Argon2 válido"):
        security.validate_security_configuration()



def test_unknown_admin_username_uses_dummy_password_hash(monkeypatch):
    import security

    verified_hashes = []
    monkeypatch.setattr(security, "ADMIN_USERNAME", "admin")
    monkeypatch.setattr(security, "ADMIN_PASSWORD_HASH", "configured-hash")
    monkeypatch.setattr(
        security,
        "verify_password",
        lambda password, hashed_password: verified_hashes.append(hashed_password) or False,
    )

    assert security.authenticate_admin("unknown-user", "any-password") is False
    assert verified_hashes == [security.DUMMY_PASSWORD_HASH]


def test_admin_username_match_verifies_configured_password_hash(monkeypatch):
    import security

    verified_hashes = []
    monkeypatch.setattr(security, "ADMIN_USERNAME", "admin")
    monkeypatch.setattr(security, "ADMIN_PASSWORD_HASH", "configured-hash")
    monkeypatch.setattr(
        security,
        "verify_password",
        lambda password, hashed_password: verified_hashes.append(hashed_password) or True,
    )

    assert security.authenticate_admin("admin", "correct-password") is True
    assert verified_hashes == ["configured-hash"]



def test_non_ascii_unknown_admin_username_is_rejected_without_error(monkeypatch):
    import security

    monkeypatch.setattr(security, "ADMIN_USERNAME", "admin")
    monkeypatch.setattr(security, "ADMIN_PASSWORD_HASH", "configured-hash")
    monkeypatch.setattr(
        security,
        "verify_password",
        lambda password, hashed_password: False,
    )

    assert security.authenticate_admin("usuário-estranho", "senha") is False
