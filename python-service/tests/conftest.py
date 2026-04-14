"""
Shared pytest fixtures for all test modules.
"""
import os
import pytest

# Set env vars before any app import
os.environ.setdefault('JWT_SECRET_KEY', 'test-only-secret-key-do-not-use-in-prod')
os.environ.setdefault('SERVICE_API_KEY', 'test-service-api-key')
os.environ.setdefault('JAVA_SERVICE_URL', 'http://localhost:8080')
os.environ.setdefault('UPLOAD_FOLDER', '/tmp/test-encrypted')

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app


@pytest.fixture(scope='session')
def app():
    """Create application for the test session."""
    application = create_app()
    application.config['TESTING'] = True
    application.config['UPLOAD_FOLDER'] = '/tmp/test-encrypted'
    os.makedirs('/tmp/test-encrypted', exist_ok=True)
    yield application


@pytest.fixture(scope='session')
def client(app):
    """Test client for the session."""
    return app.test_client()


@pytest.fixture(scope='session')
def admin_token(client):
    """Get admin JWT token once for the whole test session."""
    r = client.post('/api/auth/login',
                    json={'username': 'admin', 'password': 'Admin@1234'})
    assert r.status_code == 200, f"Admin login failed: {r.get_data(as_text=True)}"
    return r.get_json()['token']


@pytest.fixture(scope='session')
def user_token(client):
    """Get user JWT token once for the whole test session."""
    r = client.post('/api/auth/login',
                    json={'username': 'user', 'password': 'User@1234'})
    assert r.status_code == 200, f"User login failed: {r.get_data(as_text=True)}"
    return r.get_json()['token']


# Minimal valid JPEG (1×1 pixel)
MINIMAL_JPEG = (
    b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
    b'\xff\xdb\x00C\x00' + b'\x08' * 64
    + b'\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00'
    b'\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01'
    b'\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b'
    b'\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xf5\x0a\x28\xa2\x80\xff\xd9'
)

# Minimal valid PNG (1×1 pixel, white)
MINIMAL_PNG = (
    b'\x89PNG\r\n\x1a\n'
    b'\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02'
    b'\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01'
    b'\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
)
