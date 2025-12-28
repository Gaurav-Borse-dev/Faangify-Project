from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import get_db
from datetime import datetime
from bson import ObjectId

flashcards_bp = Blueprint('flashcards', __name__, url_prefix='/api/flashcards')

@flashcards_bp.route('/decks', methods=['GET'])
@jwt_required()
def get_decks():
    """Get all flashcard decks for user"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        decks = list(db.flashcard_decks.find({'user_id': user_id}))
        
        for deck in decks:
            deck['id'] = str(deck['_id'])
            del deck['_id']
            if 'created_at' in deck:
                deck['created_at'] = deck['created_at'].isoformat()
        
        return jsonify({'decks': decks}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flashcards_bp.route('/decks', methods=['POST'])
@jwt_required()
def create_deck():
    """Create a new flashcard deck"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if 'name' not in data:
            return jsonify({'error': 'name is required'}), 400
        
        db = get_db().db
        
        deck_data = {
            'user_id': user_id,
            'name': data['name'],
            'description': data.get('description', ''),
            'category': data.get('category', 'General'),
            'card_count': 0,
            'created_at': datetime.utcnow()
        }
        
        result = db.flashcard_decks.insert_one(deck_data)
        deck_data['id'] = str(result.inserted_id)
        del deck_data['_id']
        
        return jsonify({
            'message': 'Deck created successfully',
            'deck': deck_data
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flashcards_bp.route('/<deck_id>', methods=['GET'])
@jwt_required()
def get_cards(deck_id):
    """Get all flashcards in a deck"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        cards = list(db.flashcards.find({
            'user_id': user_id,
            'deck_id': deck_id
        }))
        
        for card in cards:
            card['id'] = str(card['_id'])
            del card['_id']
            if 'created_at' in card:
                card['created_at'] = card['created_at'].isoformat()
            if 'next_review' in card:
                card['next_review'] = card['next_review'].isoformat()
        
        return jsonify({'cards': cards}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flashcards_bp.route('/', methods=['POST'])
@jwt_required()
def create_card():
    """Create a new flashcard"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        required_fields = ['deck_id', 'front', 'back']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        db = get_db().db
        
        card_data = {
            'user_id': user_id,
            'deck_id': data['deck_id'],
            'front': data['front'],
            'back': data['back'],
            'difficulty': 0,
            'interval': 0,
            'ease_factor': 2.5,
            'repetitions': 0,
            'next_review': datetime.utcnow(),
            'created_at': datetime.utcnow()
        }
        
        result = db.flashcards.insert_one(card_data)
        
        # Update deck card count
        db.flashcard_decks.update_one(
            {'_id': ObjectId(data['deck_id'])},
            {'$inc': {'card_count': 1}}
        )
        
        card_data['id'] = str(result.inserted_id)
        del card_data['_id']
        
        return jsonify({
            'message': 'Card created successfully',
            'card': card_data
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flashcards_bp.route('/<card_id>/review', methods=['POST'])
@jwt_required()
def review_card(card_id):
    """Review a flashcard and update spaced repetition data"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if 'quality' not in data:  # 0-5 scale
            return jsonify({'error': 'quality is required'}), 400
        
        quality = int(data['quality'])
        if quality < 0 or quality > 5:
            return jsonify({'error': 'quality must be between 0 and 5'}), 400
        
        db = get_db().db
        
        card = db.flashcards.find_one({
            '_id': ObjectId(card_id),
            'user_id': user_id
        })
        
        if not card:
            return jsonify({'error': 'Card not found'}), 404
        
        # SM-2 algorithm for spaced repetition
        ease_factor = card.get('ease_factor', 2.5)
        repetitions = card.get('repetitions', 0)
        interval = card.get('interval', 0)
        
        if quality >= 3:
            if repetitions == 0:
                interval = 1
            elif repetitions == 1:
                interval = 6
            else:
                interval = round(interval * ease_factor)
            repetitions += 1
        else:
            repetitions = 0
            interval = 1
        
        ease_factor = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        ease_factor = max(1.3, ease_factor)
        
        next_review = datetime.utcnow()
        from datetime import timedelta
        next_review += timedelta(days=interval)
        
        db.flashcards.update_one(
            {'_id': ObjectId(card_id)},
            {'$set': {
                'ease_factor': ease_factor,
                'repetitions': repetitions,
                'interval': interval,
                'next_review': next_review,
                'last_reviewed': datetime.utcnow()
            }}
        )
        
        return jsonify({
            'message': 'Card reviewed successfully',
            'next_review': next_review.isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
