import logging
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify, current_app, g
import jwt
import bcrypt

from app.middleware.auth import get_user, token_required

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    if not request.is_json:
        return jsonify({'error': 'JSON required'}), 415

    data     = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400

    user = get_user(username)

    # Always run bcrypt — prevents timing-based username enumeration
    dummy = bcrypt.hashpw(b'x', bcrypt.gensalt())
    check = user['hash'].encode() if user else dummy

    if not user or not bcrypt.checkpw(password.encode(), check):
        logger.warning("Failed login attempt for username='%s'", username)
        return jsonify({'error': 'Invalid credentials'}), 401

    token = jwt.encode(
        {
            'sub':      user['id'],
            'username': username,
            'role':     user['role'],
            'exp':      datetime.now(timezone.utc) + timedelta(hours=1)
        },
        current_app.config['SECRET_KEY'],
        algorithm='HS256'
    )

    logger.info("Login success: %s (%s)", username, user['role'])
    return jsonify({'token': token, 'username': username, 'role': user['role']}), 200


@auth_bp.route('/me', methods=['GET'])
@token_required
def me():
    return jsonify({'username': g.user['username'], 'role': g.user['role']}), 200
