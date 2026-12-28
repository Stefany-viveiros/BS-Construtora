import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app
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

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides.pop(get_current_admin, None)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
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
