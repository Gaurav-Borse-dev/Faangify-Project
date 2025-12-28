from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from models.submission_model import Submission
from models.user import User
from models.progress import Progress
from utils.judge0_client import submit_code, get_submission, run_test_cases

submissions_bp = Blueprint('submissions', __name__, url_prefix='/api/submit')

@submissions_bp.route('/', methods=['POST'])
@jwt_required()
def submit_solution():
    """Submit code for a question"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['question_id', 'source_code', 'language']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        question_id = data['question_id']
        source_code = data['source_code']
        language = data['language']
        stdin = data.get('stdin', '')
        
        db = get_db().db
        
        # Get question to get test cases
        question = db.questions.find_one({'_id': question_id})
        
        if not question:
            return jsonify({'error': 'Question not found'}), 404
        
        # Run test cases if available
        if question.get('test_cases'):
            result = run_test_cases(
                source_code=source_code,
                language=language,
                test_cases=question['test_cases']
            )
        else:
            # Single submission
            result = submit_code(
                source_code=source_code,
                language=language,
                stdin=stdin,
                wait=True
            )
        
        # Save submission
        submission_data = {
            'user_id': user_id,
            'question_id': question_id,
            'source_code': source_code,
            'language': language,
            'stdin': stdin,
            'status': result.get('status', 'Unknown'),
            'passed': result.get('success', False) or result.get('all_passed', False),
            'stdout': result.get('stdout', ''),
            'stderr': result.get('stderr', ''),
            'time': result.get('time', 0),
            'memory': result.get('memory', 0),
            'judge_response': result
        }
        
        submission = Submission.create_submission(db, submission_data)
        
        # Update progress if passed
        if submission_data['passed']:
            Progress.record_completion(
                db,
                user_id,
                question_id,
                source_code,
                result.get('time', 0),
                language
            )
            
            # Add XP
            User.add_xp(db, user_id, 50)
        
        return jsonify({
            'message': 'Code submitted successfully',
            'submission': submission,
            'result': result
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@submissions_bp.route('/status/<token>', methods=['GET'])
@jwt_required()
def get_submission_status(token):
    """Get submission status by token (for async submissions)"""
    try:
        result = get_submission(token)
        
        return jsonify({
            'result': result
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@submissions_bp.route('/history', methods=['GET'])
@jwt_required()
def get_submission_history():
    """Get user's submission history"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        limit = int(request.args.get('limit', 50))
        question_id = request.args.get('question_id')
        
        if question_id:
            submissions = Submission.find_by_question(db, user_id, question_id)
        else:
            submissions = Submission.find_by_user(db, user_id, limit)
        
        return jsonify({
            'submissions': submissions,
            'total': len(submissions)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500