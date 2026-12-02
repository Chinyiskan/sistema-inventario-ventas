"""Rutas de autenticación y gestión básica de usuarios."""

from flask import Blueprint, g, jsonify, request

from app.auth import generate_token, require_auth, require_role
from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Debes ingresar correo y contraseña."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password) or not user.active:
        return jsonify({"error": "Credenciales incorrectas."}), 401

    token = generate_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.get("/me")
@require_auth
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.get("/users")
@require_role("admin")
def list_users():
    users = User.query.order_by(User.id.asc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200
