"""
FAANGify Backend API
Main Flask application with all routes
"""
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from models.database import init_db
import os

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # CORS Configuration
    CORS(app, resources={
        r"/api/*": {
            "origins": app.config['CORS_ORIGINS'],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "expose_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # JWT Configuration
    jwt = JWTManager(app)
    
    # Error handlers for JWT
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({
            'error': 'Token has expired',
            'message': 'Please log in again'
        }), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({
            'error': 'Invalid token',
            'message': 'Signature verification failed'
        }), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({
            'error': 'Authorization required',
            'message': 'Request does not contain an access token'
        }), 401
    
    # Initialize database
    init_db(app)
    
    # Register blueprints
    from routes.auth import auth_bp
    from routes.resume import resume_bp
    from routes.coding import coding_bp
    from routes.interview import interview_bp
    from routes.questions import questions_bp
    from routes.progress import progress_bp
    from routes.bookmarks import bookmarks_bp
    from routes.study_notes import study_notes_bp
    from routes.flashcards import flashcards_bp
    from routes.submissions import submissions_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(coding_bp)
    app.register_blueprint(interview_bp)
    app.register_blueprint(questions_bp)
    app.register_blueprint(progress_bp)
    app.register_blueprint(bookmarks_bp)
    app.register_blueprint(study_notes_bp)
    app.register_blueprint(flashcards_bp)
    app.register_blueprint(submissions_bp)
    
    # Create upload directories
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'resumes'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'interviews'), exist_ok=True)
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'message': 'FAANGify API is running',
            'version': '1.0.0'
        }), 200
    
    # Root endpoint
    @app.route('/', methods=['GET'])
    def root():
        return jsonify({
            'message': 'FAANGify Interview Prep API',
            'version': '1.0.0',
            'endpoints': {
                'auth': '/api/auth',
                'resume': '/api/resume',
                'coding': '/api/coding',
                'interview': '/api/interview',
                'questions': '/api/questions',
                'progress': '/api/progress'
            }
        }), 200
    
    # Global error handler
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'error': 'Not found',
            'message': 'The requested endpoint does not exist'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=app.config['DEBUG']
    )
