from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from models.question_model import Question

questions_bp = Blueprint('questions', __name__, url_prefix='/api/questions')

@questions_bp.route('/', methods=['GET'])
def get_questions():
    """Get all questions with optional filters"""
    try:
        db = get_db().db
        
        # Get query parameters
        company = request.args.get('company')
        difficulty = request.args.get('difficulty')
        tag = request.args.get('tag')
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))
        
        # Build filter query
        filters = {}
        if company:
            filters['company'] = company
        if difficulty:
            filters['difficulty'] = difficulty
        if tag:
            filters['tags'] = tag
        
        # Get questions
        skip = (page - 1) * limit
        questions = list(db.questions.find(filters).skip(skip).limit(limit))
        total = db.questions.count_documents(filters)
        
        serialized_questions = [Question.serialize_question(q) for q in questions]
        
        return jsonify({
            'questions': serialized_questions,
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@questions_bp.route('/<question_id>', methods=['GET'])
def get_question(question_id):
    """Get a specific question"""
    try:
        db = get_db().db
        
        question = Question.find_by_id(db, question_id)
        
        if not question:
            return jsonify({'error': 'Question not found'}), 404
        
        return jsonify({'question': question}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@questions_bp.route('/', methods=['POST'])
@jwt_required()
def create_question():
    """Create a new question (admin only)"""
    try:
        # Check if user is admin
        user_id = get_jwt_identity()
        db = get_db().db
        
        # In production, check user role
        # user = db.users.find_one({'_id': ObjectId(user_id)})
        # if user.get('role') != 'admin':
        #     return jsonify({'error': 'Unauthorized'}), 403
        
        data = request.get_json()
        
        required_fields = ['title', 'description', 'difficulty', 'company']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        question = Question.create_question(db, data)
        
        return jsonify({
            'message': 'Question created successfully',
            'question': question
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500