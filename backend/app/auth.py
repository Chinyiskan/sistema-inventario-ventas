"""Autenticación basada en tokens firmados y control de acceso por roles (admin / vendedor)."""

from functools import wraps
from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.extensions import db
from app.models import User


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="inventory-auth-token")


def generate_token(user: User) -> str:
    serializer = _get_serializer()
    return serializer.dumps({"user_id": user.id, "role": user.role})


def decode_token(token: str) -> dict | None:
    serializer = _get_serializer()
    max_age = current_app.config.get("TOKEN_EXPIRATION_SECONDS", 86400)
    try:
        return serializer.loads(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = None
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()

        if not token:
            return jsonify({"error": "Autenticación requerida. Inicia sesión para continuar."}), 401

        payload = decode_token(token)
        if not payload:
            return jsonify({"error": "Token inválido o expirado."}), 401

        user = db.session.get(User, payload["user_id"])
        if not user or not user.active:
            return jsonify({"error": "Usuario no válido o inactivo."}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.current_user.role not in allowed_roles:
                return jsonify({
                    "error": f"Permiso denegado. Esta acción requiere rol: {', '.join(allowed_roles)}."
                }), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
