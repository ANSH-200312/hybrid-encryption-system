import os, uuid, json, logging
from flask import Blueprint, request, jsonify, send_file, current_app, g
import io

from app.middleware.auth import token_required, admin_required
from app.services.aes_service import AESService
from app.services.rsa_client import RSAClient

logger = logging.getLogger(__name__)
images_bp = Blueprint('images', __name__)

aes = AESService()

# In-memory registry {image_id: metadata} — replace with DB in production
_registry = {}

def get_rsa():
    return RSAClient(current_app.config['JAVA_SERVICE_URL'])

# ─────────────────────────────────────────
#  POST /api/images/encrypt
# ─────────────────────────────────────────
@images_bp.route('/encrypt', methods=['POST'])
@token_required
def encrypt():
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400

    file = request.files['image']
    if not file.filename:
        return jsonify({'error': 'Empty filename'}), 400

    data = file.read()
    if not data:
        return jsonify({'error': 'Empty file'}), 400

    # Validate image type
    valid, mime = aes.validate_image(data, file.filename)
    if not valid:
        logger.warning(f"Rejected file: {file.filename} — {mime}")
        return jsonify({'error': mime}), 400

    image_id = str(uuid.uuid4())

    try:
        # 1. AES-encrypt the image
        enc_result = aes.encrypt(data)

        # 2. Send AES key to Java for RSA encryption
        rsa = get_rsa()
        encrypted_aes_key = rsa.encrypt_key(enc_result['aes_key'], image_id)

        # 3. Save encrypted image to disk
        folder = current_app.config['UPLOAD_FOLDER']
        enc_path = os.path.join(folder, f'{image_id}.enc')
        with open(enc_path, 'w') as f:
            f.write(enc_result['ciphertext'])

        # 4. Save key metadata
        meta_path = os.path.join(folder, f'{image_id}.json')
        meta = {
            'image_id': image_id,
            'original_name': file.filename,
            'mime_type': mime,
            'encrypted_aes_key': encrypted_aes_key,
            'checksum': enc_result['checksum'],
            'uploaded_by': g.user['username']
        }
        with open(meta_path, 'w') as f:
            json.dump(meta, f)

        _registry[image_id] = {k: v for k, v in meta.items() if k != 'encrypted_aes_key'}

        logger.info(f"Encrypted: {image_id} by {g.user['username']}")
        return jsonify({'image_id': image_id, 'message': 'Encrypted successfully'}), 200

    except RuntimeError as e:
        return jsonify({'error': str(e)}), 502
    except Exception as e:
        logger.error(f"Encrypt error: {e}", exc_info=True)
        return jsonify({'error': 'Encryption failed'}), 500


# ─────────────────────────────────────────
#  POST /api/images/decrypt/<id>   (admin)
# ─────────────────────────────────────────
@images_bp.route('/decrypt/<image_id>', methods=['POST'])
@token_required
@admin_required
def decrypt(image_id):
    folder = current_app.config['UPLOAD_FOLDER']
    enc_path  = os.path.join(folder, f'{image_id}.enc')
    meta_path = os.path.join(folder, f'{image_id}.json')

    if not os.path.exists(enc_path) or not os.path.exists(meta_path):
        return jsonify({'error': 'Image not found'}), 404

    try:
        with open(enc_path) as f:
            ciphertext_b64 = f.read()
        with open(meta_path) as f:
            meta = json.load(f)

        # 1. Ask Java to RSA-decrypt the AES key
        rsa = get_rsa()
        aes_key_b64 = rsa.decrypt_key(meta['encrypted_aes_key'], image_id)

        # 2. AES-decrypt the image
        image_bytes = aes.decrypt(ciphertext_b64, aes_key_b64)

        logger.info(f"Decrypted: {image_id} by {g.user['username']}")
        return send_file(
            io.BytesIO(image_bytes),
            mimetype=meta.get('mime_type', 'image/jpeg'),
            as_attachment=True,
            download_name=f"decrypted_{meta['original_name']}"
        )

    except RuntimeError as e:
        return jsonify({'error': str(e)}), 502
    except Exception as e:
        logger.error(f"Decrypt error: {e}", exc_info=True)
        return jsonify({'error': 'Decryption failed'}), 500


# ─────────────────────────────────────────
#  GET /api/images/list   (admin)
# ─────────────────────────────────────────
@images_bp.route('/list', methods=['GET'])
@token_required
@admin_required
def list_images():
    return jsonify({'images': list(_registry.values()), 'count': len(_registry)}), 200


# ─────────────────────────────────────────
#  GET /api/images/status/<id>
# ─────────────────────────────────────────
@images_bp.route('/status/<image_id>', methods=['GET'])
@token_required
def status(image_id):
    record = _registry.get(image_id)
    if not record:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(record), 200


# ─────────────────────────────────────────
#  GET /api/images/health
# ─────────────────────────────────────────
@images_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'python-aes'}), 200
