from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from models.progress import Progress
from models.user import User

progress_bp = Blueprint('progress', __name__, url_prefix='/api/progress')

@progress_bp.route('/', methods=['GET'])
@jwt_required()
def get_progress():
    """Get user's progress"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        progress = Progress.get_user_progress(db, user_id)
        stats = Progress.get_stats(db, user_id)
        
        return jsonify({
            'progress': progress,
            'stats': stats
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@progress_bp.route('/question/<question_id>', methods=['GET'])
@jwt_required()
def get_question_progress(question_id):
    """Get progress for a specific question"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        progress = Progress.get_question_progress(db, user_id, question_id)
        
        return jsonify({'progress': progress}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@progress_bp.route('/complete', methods=['POST'])
@jwt_required()
def complete_question():
    """Record question completion"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['question_id', 'code', 'time_taken']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        db = get_db().db
        
        # Record completion
        success = Progress.record_completion(
            db,
            user_id,
            data['question_id'],
            data['code'],
            data['time_taken'],
            data.get('language', 'python')
        )
        
        if success:
            # Award XP
            xp_earned = 50  # Base XP
            difficulty_multiplier = {
                'Easy': 1,
                'Medium': 1.5,
                'Hard': 2
            }
            
            # Would need to fetch question difficulty from questions collection
            # For now, using base XP
            User.add_xp(db, user_id, xp_earned)
            User.update_streak(db, user_id)
            
            # Update completed challenges count
            completed_count = Progress.get_completed_count(db, user_id)
            User.update_user(db, user_id, {
                'completed_challenges': completed_count
            })
            
            return jsonify({
                'message': 'Progress recorded successfully',
                'xp_earned': xp_earned
            }), 200
        else:
            return jsonify({'error': 'Failed to record progress'}), 500
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@progress_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Get user statistics"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        stats = Progress.get_stats(db, user_id)
        user = User.find_by_id(db, user_id)
        
        return jsonify({
            'stats': stats,
            'user_stats': {
                'level': user.get('level', 1),
                'xp': user.get('xp', 0),
                'streak': user.get('streak', 0),
                'achievements': user.get('achievements', [])
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
