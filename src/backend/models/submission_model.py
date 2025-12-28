from datetime import datetime
from bson import ObjectId

class Submission:
    """Submission model for MongoDB"""
    
    @staticmethod
    def create_submission(db, submission_data):
        """Create a new code submission"""
        submission_data['created_at'] = datetime.utcnow()
        
        result = db.submissions.insert_one(submission_data)
        submission_data['_id'] = result.inserted_id
        
        return Submission.serialize_submission(submission_data)
    
    @staticmethod
    def find_by_id(db, submission_id):
        """Find submission by ID"""
        try:
            submission = db.submissions.find_one({'_id': ObjectId(submission_id)})
            return Submission.serialize_submission(submission) if submission else None
        except:
            return None
    
    @staticmethod
    def find_by_user(db, user_id, limit=50):
        """Find submissions by user"""
        submissions = list(db.submissions.find(
            {'user_id': user_id}
        ).sort('created_at', -1).limit(limit))
        
        return [Submission.serialize_submission(s) for s in submissions]
    
    @staticmethod
    def find_by_question(db, user_id, question_id):
        """Find submissions for a specific question"""
        submissions = list(db.submissions.find({
            'user_id': user_id,
            'question_id': question_id
        }).sort('created_at', -1))
        
        return [Submission.serialize_submission(s) for s in submissions]
    
    @staticmethod
    def serialize_submission(submission):
        """Convert submission document to JSON-serializable format"""
        if not submission:
            return None
        
        submission['id'] = str(submission['_id'])
        del submission['_id']
        
        if 'created_at' in submission:
            submission['created_at'] = submission['created_at'].isoformat()
        
        return submission