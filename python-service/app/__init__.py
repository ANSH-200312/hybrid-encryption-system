import os, logging
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY')
    app.config['UPLOAD_FOLDER'] = os.environ.get('UPLOAD_FOLDER', '/tmp/encrypted')
    app.config['JAVA_SERVICE_URL'] = os.environ.get('JAVA_SERVICE_URL', 'http://java-service:8080')

    if not app.config['SECRET_KEY']:
        raise RuntimeError("JWT_SECRET_KEY not set")

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    CORS(app)

    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s - %(message)s')

    from app.routes.auth import auth_bp
    from app.routes.images import images_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(images_bp, url_prefix='/api/images')

    @app.errorhandler(404)
    def not_found(e): return {'error': 'Not found'}, 404

    @app.errorhandler(500)
    def server_error(e): return {'error': 'Internal server error'}, 500

    return app
