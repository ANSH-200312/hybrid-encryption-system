"""
Integration tests for Flask routes.
Run from python-service/: pytest tests/ -v
"""
import io, json, os
import pytest
from unittest.mock import patch, MagicMock

from tests.conftest import MINIMAL_JPEG, MINIMAL_PNG


# ── Auth Routes ────────────────────────────────────────────────────────────────

class TestAuthLogin:

    def test_login_admin_ok(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'admin', 'password': 'Admin@1234'})
        assert r.status_code == 200
        body = r.get_json()
        assert 'token' in body
        assert body['role'] == 'admin'
        assert body['username'] == 'admin'

    def test_login_user_ok(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'user', 'password': 'User@1234'})
        assert r.status_code == 200
        assert r.get_json()['role'] == 'user'

    def test_wrong_password_401(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'admin', 'password': 'wrong'})
        assert r.status_code == 401
        assert r.get_json()['error'] == 'Invalid credentials'

    def test_unknown_user_401(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'nobody', 'password': 'x'})
        assert r.status_code == 401

    def test_missing_password_400(self, client):
        r = client.post('/api/auth/login', json={'username': 'admin'})
        assert r.status_code == 400

    def test_missing_username_400(self, client):
        r = client.post('/api/auth/login', json={'password': 'Admin@1234'})
        assert r.status_code == 400

    def test_empty_body_400(self, client):
        r = client.post('/api/auth/login', json={})
        assert r.status_code == 400

    def test_not_json_415(self, client):
        r = client.post('/api/auth/login',
                        data='username=admin&password=x',
                        content_type='application/x-www-form-urlencoded')
        assert r.status_code == 415

    def test_returns_username_and_role(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'admin', 'password': 'Admin@1234'})
        body = r.get_json()
        assert body['username'] == 'admin'
        assert body['role'] == 'admin'


class TestAuthMe:

    def test_me_with_valid_token(self, client, admin_token):
        r = client.get('/api/auth/me',
                       headers={'Authorization': f'Bearer {admin_token}'})
        assert r.status_code == 200
        assert r.get_json()['username'] == 'admin'
        assert r.get_json()['role'] == 'admin'

    def test_me_no_token_401(self, client):
        r = client.get('/api/auth/me')
        assert r.status_code == 401

    def test_me_bad_token_401(self, client):
        r = client.get('/api/auth/me',
                       headers={'Authorization': 'Bearer not.a.real.token'})
        assert r.status_code == 401

    def test_me_malformed_header_401(self, client):
        r = client.get('/api/auth/me',
                       headers={'Authorization': 'Token abc123'})
        assert r.status_code == 401


# ── Health ────────────────────────────────────────────────────────────────────

class TestHealth:

    def test_health_no_auth(self, client):
        r = client.get('/api/images/health')
        assert r.status_code == 200
        assert r.get_json()['status'] == 'ok'
        assert r.get_json()['service'] == 'python-aes'


# ── RBAC Guards ───────────────────────────────────────────────────────────────

class TestRBAC:

    def test_encrypt_no_token_401(self, client):
        r = client.post('/api/images/encrypt')
        assert r.status_code == 401

    def test_list_no_token_401(self, client):
        r = client.get('/api/images/list')
        assert r.status_code == 401

    def test_decrypt_no_token_401(self, client):
        r = client.post('/api/images/decrypt/some-id')
        assert r.status_code == 401

    def test_status_no_token_401(self, client):
        r = client.get('/api/images/status/some-id')
        assert r.status_code == 401

    def test_user_cannot_decrypt_403(self, client, user_token):
        r = client.post('/api/images/decrypt/any-id',
                        headers={'Authorization': f'Bearer {user_token}'})
        assert r.status_code == 403
        assert 'Admin' in r.get_json()['error']

    def test_user_cannot_list_403(self, client, user_token):
        r = client.get('/api/images/list',
                       headers={'Authorization': f'Bearer {user_token}'})
        assert r.status_code == 403


# ── Encrypt Endpoint ──────────────────────────────────────────────────────────

class TestEncrypt:

    @patch('app.routes.images.RSAClient')
    def test_encrypt_jpeg_ok(self, MockRSA, client, admin_token):
        MockRSA.return_value.encrypt_key.return_value = 'mock-enc-key=='
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (io.BytesIO(MINIMAL_JPEG), 'test.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 200
        body = r.get_json()
        assert 'image_id' in body
        assert body['message'] == 'Encrypted successfully'

    @patch('app.routes.images.RSAClient')
    def test_encrypt_png_ok(self, MockRSA, client, admin_token):
        MockRSA.return_value.encrypt_key.return_value = 'mock-enc-key=='
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (io.BytesIO(MINIMAL_PNG), 'image.png', 'image/png')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 200

    @patch('app.routes.images.RSAClient')
    def test_encrypt_by_user_ok(self, MockRSA, client, user_token):
        """Regular users CAN encrypt."""
        MockRSA.return_value.encrypt_key.return_value = 'mock-enc-key=='
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {user_token}'},
            data={'image': (io.BytesIO(MINIMAL_JPEG), 'test.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 200

    def test_encrypt_no_file_400(self, client, admin_token):
        r = client.post('/api/images/encrypt',
                        headers={'Authorization': f'Bearer {admin_token}'},
                        content_type='multipart/form-data')
        assert r.status_code == 400
        assert 'No image' in r.get_json()['error']

    def test_encrypt_php_disguised_as_jpg_400(self, client, admin_token):
        fake = io.BytesIO(b'<?php system($_GET["c"]); ?>')
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (fake, 'shell.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 400

    def test_encrypt_empty_file_400(self, client, admin_token):
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (io.BytesIO(b''), 'empty.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 400

    @patch('app.routes.images.RSAClient')
    def test_encrypt_java_unavailable_502(self, MockRSA, client, admin_token):
        MockRSA.return_value.encrypt_key.side_effect = RuntimeError('RSA key service unavailable')
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (io.BytesIO(MINIMAL_JPEG), 'test.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 502


# ── Decrypt Endpoint ──────────────────────────────────────────────────────────

class TestDecrypt:

    def test_decrypt_not_found_404(self, client, admin_token):
        r = client.post(
            '/api/images/decrypt/00000000-0000-0000-0000-000000000000',
            headers={'Authorization': f'Bearer {admin_token}'}
        )
        assert r.status_code == 404

    @patch('app.routes.images.RSAClient')
    def test_decrypt_full_roundtrip(self, MockRSA, client, admin_token, app):
        """Encrypt then decrypt — verifies the full pipeline."""
        from app.services.aes_service import AESService

        # Step 1: encrypt
        MockRSA.return_value.encrypt_key.return_value = 'placeholder-enc-key'
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (io.BytesIO(MINIMAL_JPEG), 'photo.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        assert r.status_code == 200
        image_id = r.get_json()['image_id']

        # Step 2: patch the metadata with a real AES-encrypted ciphertext
        svc = AESService()
        enc = svc.encrypt(MINIMAL_JPEG)
        folder = app.config['UPLOAD_FOLDER']

        # Overwrite .enc file with the real ciphertext
        with open(os.path.join(folder, f'{image_id}.enc'), 'w') as f:
            f.write(enc['ciphertext'])

        # Patch the metadata to store the real encrypted key
        meta_path = os.path.join(folder, f'{image_id}.json')
        with open(meta_path) as f:
            meta = json.load(f)
        meta['encrypted_aes_key'] = 'rsa-wrapped-' + enc['aes_key']
        with open(meta_path, 'w') as f:
            json.dump(meta, f)

        # Mock Java decrypt to return the real AES key
        MockRSA.return_value.decrypt_key.return_value = enc['aes_key']

        # Step 3: decrypt
        r = client.post(f'/api/images/decrypt/{image_id}',
                        headers={'Authorization': f'Bearer {admin_token}'})
        assert r.status_code == 200
        assert r.content_type.startswith('image/')
        assert r.data == MINIMAL_JPEG


# ── Status & List ─────────────────────────────────────────────────────────────

class TestStatusAndList:

    def test_status_not_found(self, client, admin_token):
        r = client.get('/api/images/status/nonexistent',
                       headers={'Authorization': f'Bearer {admin_token}'})
        assert r.status_code == 404

    @patch('app.routes.images.RSAClient')
    def test_status_after_encrypt(self, MockRSA, client, admin_token):
        MockRSA.return_value.encrypt_key.return_value = 'enc-key'
        r = client.post(
            '/api/images/encrypt',
            headers={'Authorization': f'Bearer {admin_token}'},
            data={'image': (io.BytesIO(MINIMAL_JPEG), 'check.jpg', 'image/jpeg')},
            content_type='multipart/form-data'
        )
        image_id = r.get_json()['image_id']

        r2 = client.get(f'/api/images/status/{image_id}',
                        headers={'Authorization': f'Bearer {admin_token}'})
        assert r2.status_code == 200
        assert r2.get_json()['image_id'] == image_id

    def test_list_empty_ok(self, client, admin_token):
        r = client.get('/api/images/list',
                       headers={'Authorization': f'Bearer {admin_token}'})
        assert r.status_code == 200
        body = r.get_json()
        assert 'images' in body
        assert 'count' in body
        assert isinstance(body['images'], list)
