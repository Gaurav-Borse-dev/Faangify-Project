from datetime import datetime
from bson import ObjectId

class Progress:
    """Progress tracking model for MongoDB"""
    
    @staticmethod
    def record_completion(db, user_id, question_id, code, time_taken, language='python'):
        """Record a question completion"""
        progress_data = {
            'user_id': user_id,
            'question_id': question_id,
            'code': code,
            'time_taken': time_taken,
            'language': language,
            'completed_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        # Update or insert
        result = db.progress.update_one(
            {'user_id': user_id, 'question_id': question_id},
            {'$set': progress_data},
            upsert=True
        )
        
        return result.upserted_id or result.modified_count > 0
    
    @staticmethod
    def get_user_progress(db, user_id):
        """Get all progress for a user"""
        progress = list(db.progress.find({'user_id': user_id}))
        return [Progress.serialize_progress(p) for p in progress]
    
    @staticmethod
    def get_question_progress(db, user_id, question_id):
        """Get progress for a specific question"""
        progress = db.progress.find_one({
            'user_id': user_id,
            'question_id': question_id
        })
        return Progress.serialize_progress(progress) if progress else None
    
    @staticmethod
    def get_completed_count(db, user_id):
        """Get count of completed questions"""
        return db.progress.count_documents({'user_id': user_id})
    
    @staticmethod
    def get_stats(db, user_id):
        """Get comprehensive progress statistics"""
        completed_questions = list(db.progress.find({'user_id': user_id}))
        
        total_time = sum(q.get('time_taken', 0) for q in completed_questions)
        avg_time = total_time / len(completed_questions) if completed_questions else 0
        
        # Group by difficulty
        difficulty_stats = {}
        for question in completed_questions:
            # This would need to join with questions collection in real implementation
            pass
        
        return {
            'total_completed': len(completed_questions),
            'total_time_spent': total_time,
            'average_time': avg_time,
            'recent_completions': sorted(
                completed_questions,
                key=lambda x: x.get('completed_at', datetime.min),
                reverse=True
            )[:10]
        }
    
    @staticmethod
    def serialize_progress(progress):
        """Convert progress document to JSON-serializable format"""
        if not progress:
            return None
        
        progress['id'] = str(progress['_id'])
        del progress['_id']
        
        if 'completed_at' in progress:
            progress['completed_at'] = progress['completed_at'].isoformat()
        if 'updated_at' in progress:
            progress['updated_at'] = progress['updated_at'].isoformat()
        
        return progress
