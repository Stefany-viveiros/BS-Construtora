import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash


load_dotenv()


SECRET_KEY = os.getenv("SECRET_KEY")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
MIN_SECRET_KEY_LENGTH = 32

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
# Equalize the password-hash work for unknown usernames and missing credentials.
DUMMY_PASSWORD_HASH = password_hash.hash(os.urandom(32).hex())


def validate_security_configuration() -> None:
    """Fail closed when the runtime environment or production auth is misconfigured."""
    supported_environments = {"development", "dev", "test", "testing", "production", "prod"}
    if APP_ENV not in supported_environments:
        raise RuntimeError(
            "APP_ENV inválido. Use development, test ou production."
        )
    if APP_ENV not in {"production", "prod"}:
        return

    if not SECRET_KEY or len(SECRET_KEY.encode("utf-8")) < MIN_SECRET_KEY_LENGTH:
        raise RuntimeError(
            "Em produção, SECRET_KEY deve ter pelo menos 32 bytes aleatórios."
        )
    if SECRET_KEY.lower().startswith(("substitua", "change-me", "your-secret")):
        raise RuntimeError("SECRET_KEY ainda contém um valor de exemplo.")
    if not ADMIN_USERNAME or not ADMIN_USERNAME.strip():
        raise RuntimeError("ADMIN_USERNAME precisa estar configurado em produção.")
    if not ADMIN_PASSWORD_HASH or not ADMIN_PASSWORD_HASH.startswith("$argon2"):
        raise RuntimeError(
            "ADMIN_PASSWORD_HASH deve conter um hash Argon2 válido em produção."
        )
    if "SUBSTITUA" in ADMIN_PASSWORD_HASH.upper():
        raise RuntimeError("ADMIN_PASSWORD_HASH ainda contém um valor de exemplo.")
    try:
        # Verify the encoded hash structure at startup; a mismatch is expected,
        # because this is only a format/configuration check, not a login attempt.
        password_hash.verify("configuration-validation-only", ADMIN_PASSWORD_HASH)
    except Exception as exc:
        raise RuntimeError(
            "ADMIN_PASSWORD_HASH não contém um hash Argon2 válido."
        ) from exc


validate_security_configuration()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    try:
        return password_hash.verify(plain_password, hashed_password)
    except (TypeError, ValueError):
        # A malformed environment hash must fail authentication, not crash login.
        return False


def create_access_token(
    username: str,
    expires_delta: timedelta | None = None,
) -> str:
    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY não configurada.")

    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {
        "sub": username,
        "role": "admin",
        "exp": expire,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_admin(username: str, password: str) -> bool:
    configured_username = ADMIN_USERNAME or ""
    username_matches = bool(configured_username) and hmac.compare_digest(
        username.encode("utf-8"),
        configured_username.encode("utf-8"),
    )
    configured_hash = ADMIN_PASSWORD_HASH if username_matches and ADMIN_PASSWORD_HASH else DUMMY_PASSWORD_HASH
    password_matches = verify_password(password, configured_hash)
    return bool(username_matches and ADMIN_PASSWORD_HASH and password_matches)


def get_current_admin(token: str = Depends(oauth2_scheme)) -> str:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY não configurada.")

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role")
        if (
            not username
            or role != "admin"
            or username != ADMIN_USERNAME
        ):
            raise credentials_exception
        return username
    except InvalidTokenError:
        raise credentials_exception
