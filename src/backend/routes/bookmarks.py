from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from datetime import datetime
from bson import ObjectId

bookmarks_bp = Blueprint('bookmarks', __name__, url_prefix='/api/bookmarks')

@bookmarks_bp.route('/', methods=['GET'])
@jwt_required()
def get_bookmarks():
    """Get all bookmarks for user"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        bookmarks = list(db.bookmarks.find({'user_id': user_id}))
        
        # Serialize bookmarks
        for bookmark in bookmarks:
            bookmark['id'] = str(bookmark['_id'])
            del bookmark['_id']
            if 'created_at' in bookmark:
                bookmark['created_at'] = bookmark['created_at'].isoformat()
        
        return jsonify({'bookmarks': bookmarks}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bookmarks_bp.route('/', methods=['POST'])
@jwt_required()
def add_bookmark():
    """Add a bookmark"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if 'question_id' not in data:
            return jsonify({'error': 'question_id is required'}), 400
        
        db = get_db().db
        
        # Check if already bookmarked
        existing = db.bookmarks.find_one({
            'user_id': user_id,
            'question_id': data['question_id']
        })
        
        if existing:
            return jsonify({'error': 'Already bookmarked'}), 409
        
        bookmark_data = {
            'user_id': user_id,
            'question_id': data['question_id'],
            'notes': data.get('notes', ''),
            'tags': data.get('tags', []),
            'created_at': datetime.utcnow()
        }
        
        result = db.bookmarks.insert_one(bookmark_data)
        bookmark_data['id'] = str(result.inserted_id)
        del bookmark_data['_id']
        
        return jsonify({
            'message': 'Bookmark added successfully',
            'bookmark': bookmark_data
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bookmarks_bp.route('/<bookmark_id>', methods=['DELETE'])
@jwt_required()
def remove_bookmark(bookmark_id):
    """Remove a bookmark"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        result = db.bookmarks.delete_one({
            '_id': ObjectId(bookmark_id),
            'user_id': user_id
        })
        
        if result.deleted_count > 0:
            return jsonify({'message': 'Bookmark removed successfully'}), 200
        else:
            return jsonify({'error': 'Bookmark not found'}), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bookmarks_bp.route('/<bookmark_id>', methods=['PUT'])
@jwt_required()
def update_bookmark(bookmark_id):
    """Update a bookmark"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        db = get_db().db
        
        update_data = {}
        if 'notes' in data:
            update_data['notes'] = data['notes']
        if 'tags' in data:
            update_data['tags'] = data['tags']
        
        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        
        update_data['updated_at'] = datetime.utcnow()
        
        result = db.bookmarks.update_one(
            {'_id': ObjectId(bookmark_id), 'user_id': user_id},
            {'$set': update_data}
        )
        
        if result.modified_count > 0:
            return jsonify({'message': 'Bookmark updated successfully'}), 200
        else:
            return jsonify({'error': 'Bookmark not found'}), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
