import os, logging
import requests
from requests.exceptions import RequestException

logger = logging.getLogger(__name__)

class RSAClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
        self.headers = {
            'Content-Type': 'application/json',
            'X-Service-Key': os.environ.get('SERVICE_API_KEY', '')
        }

    def encrypt_key(self, aes_key_b64: str, key_id: str) -> str:
        """Send AES key to Java → get back RSA-encrypted AES key."""
        try:
            r = requests.post(
                f'{self.base_url}/api/keys/encrypt',
                json={'aesKey': aes_key_b64, 'keyId': key_id},
                headers=self.headers,
                timeout=10
            )
            r.raise_for_status()
            return r.json()['encryptedAesKey']
        except RequestException as e:
            logger.error(f'RSA service error: {e}')
            raise RuntimeError('RSA key service unavailable')

    def decrypt_key(self, encrypted_key_b64: str, key_id: str) -> str:
        """Send RSA-encrypted AES key → get back plaintext AES key."""
        try:
            r = requests.post(
                f'{self.base_url}/api/keys/decrypt',
                json={'encryptedAesKey': encrypted_key_b64, 'keyId': key_id},
                headers=self.headers,
                timeout=10
            )
            r.raise_for_status()
            return r.json()['aesKey']
        except RequestException as e:
            logger.error(f'RSA service error: {e}')
            raise RuntimeError('RSA key service unavailable')
