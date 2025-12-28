from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from datetime import datetime
from bson import ObjectId

study_notes_bp = Blueprint('study_notes', __name__, url_prefix='/api/study-notes')

@study_notes_bp.route('/', methods=['GET'])
@jwt_required()
def get_notes():
    """Get all study notes for user"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        notes = list(db.study_notes.find({'user_id': user_id}).sort('created_at', -1))
        
        # Serialize notes
        for note in notes:
            note['id'] = str(note['_id'])
            del note['_id']
            if 'created_at' in note:
                note['created_at'] = note['created_at'].isoformat()
            if 'updated_at' in note:
                note['updated_at'] = note['updated_at'].isoformat()
        
        return jsonify({'notes': notes}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@study_notes_bp.route('/', methods=['POST'])
@jwt_required()
def create_note():
    """Create a new study note"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['title', 'content']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        db = get_db().db
        
        note_data = {
            'user_id': user_id,
            'title': data['title'],
            'content': data['content'],
            'category': data.get('category', 'General'),
            'tags': data.get('tags', []),
            'question_id': data.get('question_id'),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        result = db.study_notes.insert_one(note_data)
        note_data['id'] = str(result.inserted_id)
        del note_data['_id']
        
        return jsonify({
            'message': 'Note created successfully',
            'note': note_data
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@study_notes_bp.route('/<note_id>', methods=['PUT'])
@jwt_required()
def update_note(note_id):
    """Update a study note"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        db = get_db().db
        
        update_data = {}
        allowed_fields = ['title', 'content', 'category', 'tags']
        for field in allowed_fields:
            if field in data:
                update_data[field] = data[field]
        
        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        
        update_data['updated_at'] = datetime.utcnow()
        
        result = db.study_notes.update_one(
            {'_id': ObjectId(note_id), 'user_id': user_id},
            {'$set': update_data}
        )
        
        if result.modified_count > 0:
            return jsonify({'message': 'Note updated successfully'}), 200
        else:
            return jsonify({'error': 'Note not found'}), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@study_notes_bp.route('/<note_id>', methods=['DELETE'])
@jwt_required()
def delete_note(note_id):
    """Delete a study note"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        result = db.study_notes.delete_one({
            '_id': ObjectId(note_id),
            'user_id': user_id
        })
        
        if result.deleted_count > 0:
            return jsonify({'message': 'Note deleted successfully'}), 200
        else:
            return jsonify({'error': 'Note not found'}), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
