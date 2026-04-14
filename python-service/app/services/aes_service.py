import os, base64, secrets, hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
MAGIC_BYTES = {
    b'\xff\xd8\xff': 'image/jpeg',
    b'\x89PNG\r\n': 'image/png',
    b'GIF89a': 'image/gif',
    b'GIF87a': 'image/gif',
    b'BM': 'image/bmp',
}

class AESService:

    def validate_image(self, data: bytes, filename: str) -> tuple[bool, str]:
        ext = os.path.splitext(filename.lower())[1]
        if ext not in ALLOWED_EXTENSIONS:
            return False, f'Extension {ext} not allowed'
        for magic, mime in MAGIC_BYTES.items():
            if data.startswith(magic):
                return True, mime
        # WebP check
        if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
            return True, 'image/webp'
        return False, 'File does not match image signature'

    def encrypt(self, data: bytes) -> dict:
        key = secrets.token_bytes(32)   # AES-256
        iv  = secrets.token_bytes(16)   # CBC IV

        padder = padding.PKCS7(128).padder()
        padded = padder.update(data) + padder.finalize()

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        enc = cipher.encryptor()
        ciphertext = enc.update(padded) + enc.finalize()

        return {
            'ciphertext': base64.b64encode(iv + ciphertext).decode(),
            'aes_key':    base64.b64encode(key).decode(),
            'checksum':   hashlib.sha256(data).hexdigest()
        }

    def decrypt(self, ciphertext_b64: str, aes_key_b64: str) -> bytes:
        raw = base64.b64decode(ciphertext_b64)
        key = base64.b64decode(aes_key_b64)

        iv, ciphertext = raw[:16], raw[16:]

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        dec = cipher.decryptor()
        padded = dec.update(ciphertext) + dec.finalize()

        unpadder = padding.PKCS7(128).unpadder()
        return unpadder.update(padded) + unpadder.finalize()
