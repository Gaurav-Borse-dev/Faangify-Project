from flask import Blueprint, request, jsonify, redirect
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models.database import get_db
from models.user import User
from datetime import datetime
from services.oauth import get_google_auth_url, exchange_google_code, get_github_auth_url, exchange_github_code

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'email', 'password']
        if 'contactMethod' in data and data['contactMethod'] == 'phone':
            required_fields = ['name', 'phone', 'password']
        
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'error': f'{field} is required'}), 400
        
        db = get_db().db
        
        # Check if user already exists
        contact_field = data.get('email') or data.get('phone')
        existing_user = User.find_by_contact(db, contact_field)
        if existing_user:
            return jsonify({'error': 'User already exists'}), 409
        
        # Create user
        user_data = {
            'name': data['name'],
            'email': data.get('email', ''),
            'phone': data.get('phone', ''),
            'password': data['password'],
            'contactMethod': data.get('contactMethod', 'email'),
            'provider': data.get('provider', 'email'),  # email, google, github, linkedin
            'avatar': data.get('avatar', ''),
            'level': 1,
            'xp': 0,
            'streak': 0,
            'achievements': [],
            'completedChallenges': 0
        }
        
        user = User.create_user(db, user_data)
        
        # Create access token
        access_token = create_access_token(identity=user['id'])
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user,
            'access_token': access_token
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        contact_field = data.get('email') or data.get('phone')
        password = data.get('password')
        
        if not contact_field or not password:
            return jsonify({'error': 'Email/phone and password are required'}), 400
        
        db = get_db().db
        
        # Find user
        user = User.find_by_contact(db, contact_field)
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # For social login users, skip password check
        if user.get('provider') != 'email':
            return jsonify({'error': 'Please use social login'}), 400
        
        # Verify password - need to get password from db
        user_with_password = db.users.find_one({'$or': [{'email': contact_field}, {'phone': contact_field}]})
        if not user_with_password or not User.verify_password(user_with_password['password'], password):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Update last login
        User.update_user(db, user['id'], {'last_login': datetime.utcnow()})
        
        # Create access token
        access_token = create_access_token(identity=user['id'])
        
        return jsonify({
            'message': 'Login successful',
            'user': user,
            'access_token': access_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/social-login', methods=['POST'])
def social_login():
    """Social login (Google, GitHub, LinkedIn)"""
    try:
        data = request.get_json()
        
        required_fields = ['email', 'name', 'provider']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        db = get_db().db
        
        # Check if user exists
        user = User.find_by_email(db, data['email'])
        
        if user:
            # Update last login
            User.update_user(db, user['id'], {'last_login': datetime.utcnow()})
        else:
            # Create new user
            user_data = {
                'name': data['name'],
                'email': data['email'],
                'avatar': data.get('avatar', ''),
                'provider': data['provider'],  # google, github, linkedin
                'contactMethod': 'email',
                'level': 1,
                'xp': 0,
                'streak': 0,
                'achievements': [],
                'completedChallenges': 0
            }
            user = User.create_user(db, user_data)
        
        # Create access token
        access_token = create_access_token(identity=user['id'])
        
        return jsonify({
            'message': 'Social login successful',
            'user': user,
            'access_token': access_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user information"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        user = User.find_by_id(db, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'user': user}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/update-profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        db = get_db().db
        
        # Fields that can be updated
        allowed_fields = ['name', 'avatar', 'phone', 'bio', 'targetCompany', 'targetRole']
        update_data = {k: v for k, v in data.items() if k in allowed_fields}
        
        if not update_data:
            return jsonify({'error': 'No valid fields to update'}), 400
        
        success = User.update_user(db, user_id, update_data)
        
        if success:
            user = User.find_by_id(db, user_id)
            return jsonify({
                'message': 'Profile updated successfully',
                'user': user
            }), 200
        else:
            return jsonify({'error': 'Failed to update profile'}), 500
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# OAuth Routes
import os

@auth_bp.route('/google', methods=['GET'])
def google_login():
    """Redirect to Google OAuth"""
    auth_url = get_google_auth_url()
    return redirect(auth_url)


@auth_bp.route('/google/callback', methods=['GET'])
def google_callback():
    """Handle Google OAuth callback"""
    try:
        code = request.args.get('code')
        
        if not code:
            return jsonify({'error': 'No authorization code provided'}), 400
        
        # Exchange code for user info
        user_info = exchange_google_code(code)
        
        if not user_info:
            return jsonify({'error': 'Failed to get user info from Google'}), 400
        
        db = get_db().db
        
        # Check if user exists
        user = User.find_by_email(db, user_info['email'])
        
        if user:
            # Update last login
            User.update_user(db, user['id'], {'last_login': datetime.utcnow()})
        else:
            # Create new user
            user_data = {
                'name': user_info['name'],
                'email': user_info['email'],
                'avatar': user_info.get('picture', ''),
                'provider': 'google',
                'provider_id': user_info.get('provider_id'),
                'contactMethod': 'email',
                'level': 1,
                'xp': 0,
                'streak': 0,
                'achievements': [],
                'completedChallenges': 0
            }
            user = User.create_user(db, user_data)
        
        # Create access token
        access_token = create_access_token(identity=user['id'])
        
        # Redirect to frontend with token
        frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:5173')
        return redirect(f"{frontend_url}/auth/callback?token={access_token}")
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/github', methods=['GET'])
def github_login():
    """Redirect to GitHub OAuth"""
    auth_url = get_github_auth_url()
    return redirect(auth_url)


@auth_bp.route('/github/callback', methods=['GET'])
def github_callback():
    """Handle GitHub OAuth callback"""
    try:
        code = request.args.get('code')
        
        if not code:
            return jsonify({'error': 'No authorization code provided'}), 400
        
        # Exchange code for user info
        user_info = exchange_github_code(code)
        
        if not user_info:
            return jsonify({'error': 'Failed to get user info from GitHub'}), 400
        
        db = get_db().db
        
        # Check if user exists
        user = User.find_by_email(db, user_info['email'])
        
        if user:
            # Update last login
            User.update_user(db, user['id'], {'last_login': datetime.utcnow()})
        else:
            # Create new user
            user_data = {
                'name': user_info['name'],
                'email': user_info['email'],
                'avatar': user_info.get('picture', ''),
                'provider': 'github',
                'provider_id': user_info.get('provider_id'),
                'contactMethod': 'email',
                'level': 1,
                'xp': 0,
                'streak': 0,
                'achievements': [],
                'completedChallenges': 0
            }
            user = User.create_user(db, user_data)
        
        # Create access token
        access_token = create_access_token(identity=user['id'])
        
        # Redirect to frontend with token
        frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:5173')
        return redirect(f"{frontend_url}/auth/callback?token={access_token}")
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
