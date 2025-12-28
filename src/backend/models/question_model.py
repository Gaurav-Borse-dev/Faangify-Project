from datetime import datetime
from bson import ObjectId

class Question:
    """Question model for MongoDB"""
    
    @staticmethod
    def create_question(db, question_data):
        """Create a new question"""
        question_data['created_at'] = datetime.utcnow()
        question_data['updated_at'] = datetime.utcnow()
        
        result = db.questions.insert_one(question_data)
        question_data['_id'] = result.inserted_id
        
        return Question.serialize_question(question_data)
    
    @staticmethod
    def find_by_id(db, question_id):
        """Find question by ID"""
        try:
            question = db.questions.find_one({'_id': ObjectId(question_id)})
            return Question.serialize_question(question) if question else None
        except:
            return None
    
    @staticmethod
    def find_all(db, filters=None):
        """Find all questions with optional filters"""
        query = filters or {}
        questions = list(db.questions.find(query))
        return [Question.serialize_question(q) for q in questions]
    
    @staticmethod
    def find_by_company(db, company):
        """Find questions by company"""
        questions = list(db.questions.find({'company': company}))
        return [Question.serialize_question(q) for q in questions]
    
    @staticmethod
    def serialize_question(question):
        """Convert question document to JSON-serializable format"""
        if not question:
            return None
        
        question['id'] = str(question['_id'])
        del question['_id']
        
        if 'created_at' in question:
            question['created_at'] = question['created_at'].isoformat()
        if 'updated_at' in question:
            question['updated_at'] = question['updated_at'].isoformat()
        
        return question