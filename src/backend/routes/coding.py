"""
Coding/Judge0 routes for code execution
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from models.submission_model import Submission
from models.user import User
from models.progress import Progress
from utils.judge0_client import submit_code, get_submission, run_test_cases, LANGUAGE_IDS

coding_bp = Blueprint('coding', __name__, url_prefix='/api/coding')

@coding_bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_solution():
    """
    Submit code for execution
    
    Expected JSON:
    {
        "code": "print('Hello')",
        "language": "python",
        "problemId": "q1",
        "stdin": "",
        "testCases": [{"input": "...", "expected_output": "..."}]
    }
    
    Returns:
    {
        "status": "Accepted",
        "time": "0.45s",
        "memory": "32MB",
        "testcases_passed": "8/10",
        "output": "...",
        "submission_id": "..."
    }
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        required_fields = ['code', 'language']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        source_code = data['code']
        language = data['language']
        problem_id = data.get('problemId', '')
        stdin = data.get('stdin', '')
        test_cases = data.get('testCases', [])
        
        db = get_db().db
        
        # Run test cases if provided
        if test_cases:
            result = run_test_cases(
                source_code=source_code,
                language=language,
                test_cases=test_cases
            )
            
            # Format response
            response = {
                'status': 'Accepted' if result.get('all_passed', False) else 'Failed',
                'time': f"{result['test_results'][0]['time']:.2f}s" if result['test_results'] else '0.00s',
                'memory': f"{result['test_results'][0]['memory']}KB" if result['test_results'] else '0KB',
                'testcases_passed': f"{result['passed']}/{result['total']}",
                'output': result['test_results'][0].get('actual_output', '') if result['test_results'] else '',
                'all_results': result['test_results'],
                'pass_percentage': result['pass_percentage']
            }
        else:
            # Single execution
            result = submit_code(
                source_code=source_code,
                language=language,
                stdin=stdin,
                wait=True
            )
            
            response = {
                'status': result.get('status', 'Unknown'),
                'time': f"{result.get('time', 0):.2f}s",
                'memory': f"{result.get('memory', 0)}KB",
                'testcases_passed': '1/1' if result.get('success', False) else '0/1',
                'output': result.get('stdout', ''),
                'error': result.get('stderr', '') or result.get('compile_output', '')
            }
        
        # Save submission to database
        submission_data = {
            'user_id': user_id,
            'problem_id': problem_id,
            'source_code': source_code,
            'language': language,
            'stdin': stdin,
            'status': response['status'],
            'passed': response['status'] == 'Accepted',
            'time': result.get('time', 0) if not test_cases else result['test_results'][0]['time'],
            'memory': result.get('memory', 0) if not test_cases else result['test_results'][0]['memory'],
            'judge_response': result
        }
        
        submission = Submission.create_submission(db, submission_data)
        response['submission_id'] = submission['id']
        
        # Update progress if passed
        if response['status'] == 'Accepted' and problem_id:
            Progress.record_completion(
                db,
                user_id,
                problem_id,
                source_code,
                result.get('time', 0) if not test_cases else result['test_results'][0]['time'],
                language
            )
            
            # Add XP
            User.add_xp(db, user_id, 50)
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Submission failed',
            'message': str(e)
        }), 500


@coding_bp.route('/run', methods=['POST'])
@jwt_required()
def run_code():
    """
    Run code without saving (for testing)
    
    Expected JSON:
    {
        "code": "print('Hello')",
        "language": "python",
        "stdin": ""
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        required_fields = ['code', 'language']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        result = submit_code(
            source_code=data['code'],
            language=data['language'],
            stdin=data.get('stdin', ''),
            wait=True
        )
        
        return jsonify({
            'status': result.get('status', 'Unknown'),
            'output': result.get('stdout', ''),
            'error': result.get('stderr', '') or result.get('compile_output', ''),
            'time': f"{result.get('time', 0):.2f}s",
            'memory': f"{result.get('memory', 0)}KB"
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Execution failed',
            'message': str(e)
        }), 500


@coding_bp.route('/languages', methods=['GET'])
def get_languages():
    """Get supported programming languages"""
    return jsonify({
        'languages': [
            {'name': 'Python', 'id': 'python', 'judge0_id': LANGUAGE_IDS['python']},
            {'name': 'JavaScript', 'id': 'javascript', 'judge0_id': LANGUAGE_IDS['javascript']},
            {'name': 'Java', 'id': 'java', 'judge0_id': LANGUAGE_IDS['java']},
            {'name': 'C++', 'id': 'cpp', 'judge0_id': LANGUAGE_IDS['cpp']},
            {'name': 'C', 'id': 'c', 'judge0_id': LANGUAGE_IDS['c']},
            {'name': 'C#', 'id': 'csharp', 'judge0_id': LANGUAGE_IDS['csharp']},
            {'name': 'Ruby', 'id': 'ruby', 'judge0_id': LANGUAGE_IDS['ruby']},
            {'name': 'Go', 'id': 'go', 'judge0_id': LANGUAGE_IDS['go']},
            {'name': 'Rust', 'id': 'rust', 'judge0_id': LANGUAGE_IDS['rust']},
            {'name': 'Swift', 'id': 'swift', 'judge0_id': LANGUAGE_IDS['swift']},
            {'name': 'Kotlin', 'id': 'kotlin', 'judge0_id': LANGUAGE_IDS['kotlin']},
            {'name': 'TypeScript', 'id': 'typescript', 'judge0_id': LANGUAGE_IDS['typescript']},
        ]
    }), 200


@coding_bp.route('/submissions', methods=['GET'])
@jwt_required()
def get_submissions():
    """Get user's submission history"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        limit = int(request.args.get('limit', 50))
        problem_id = request.args.get('problemId')
        
        if problem_id:
            submissions = Submission.find_by_question(db, user_id, problem_id)
        else:
            submissions = Submission.find_by_user(db, user_id, limit)
        
        return jsonify({
            'submissions': submissions,
            'total': len(submissions)
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to fetch submissions',
            'message': str(e)
        }), 500


@coding_bp.route('/status/<token>', methods=['GET'])
@jwt_required()
def get_submission_status(token):
    """Get submission status by token (for async submissions)"""
    try:
        result = get_submission(token)
        
        return jsonify({
            'status': result.get('status', 'Unknown'),
            'output': result.get('stdout', ''),
            'error': result.get('stderr', '') or result.get('compile_output', ''),
            'time': f"{result.get('time', 0):.2f}s",
            'memory': f"{result.get('memory', 0)}KB",
            'result': result
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to fetch status',
            'message': str(e)
        }), 500
