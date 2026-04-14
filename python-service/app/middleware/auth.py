import os, logging
from functools import wraps
from flask import request, jsonify, g, current_app
import jwt
import bcrypt

logger = logging.getLogger(__name__)


# ── Password helper ──────────────────────────────────────────────────────────

def _make_hash(pw: bytes) -> str:
    """Generate bcrypt hash at startup when env var not set."""
    return bcrypt.hashpw(pw, bcrypt.gensalt(12)).decode()


# ── User store ────────────────────────────────────────────────────────────────
# Default credentials:  admin / Admin@1234   |   user / User@1234
# Override in production with ADMIN_HASH and USER_HASH env vars (bcrypt hashes).
# Generate:  python3 -c "import bcrypt; print(bcrypt.hashpw(b'YourPass', bcrypt.gensalt()).decode())"

USERS = {
    'admin': {
        'id':   '1',
        'role': 'admin',
        'hash': os.environ.get('ADMIN_HASH') or _make_hash(b'Admin@1234'),
    },
    'user': {
        'id':   '2',
        'role': 'user',
        'hash': os.environ.get('USER_HASH') or _make_hash(b'User@1234'),
    },
}


def get_user(username: str) -> dict | None:
    return USERS.get(username)


# ── Decorators ────────────────────────────────────────────────────────────────

def token_required(f):
    """Validates JWT Bearer token. Sets g.user on success."""
    @wraps(f)
    def decorated(*args, **kwargs):
        header = request.headers.get('Authorization', '')
        if not header.startswith('Bearer '):
            return jsonify({'error': 'Token missing'}), 401
        token = header[7:]
        try:
            payload = jwt.decode(
                token,
                current_app.config['SECRET_KEY'],
                algorithms=['HS256']
            )
            g.user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Must be used AFTER @token_required. Rejects non-admin roles."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = g.get('user', {})
        if user.get('role') != 'admin':
            logger.warning("Access denied: user='%s' tried admin endpoint '%s'",
                           user.get('username'), request.path)
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated
