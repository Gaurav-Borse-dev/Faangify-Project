from datetime import datetime
from bson import ObjectId

class InterviewSession:
    """Interview session model for MongoDB"""
    
    @staticmethod
    def create_session(db, session_data):
        """Create a new interview session"""
        session_data['created_at'] = datetime.utcnow()
        session_data['status'] = 'in_progress'
        
        result = db.interview_sessions.insert_one(session_data)
        session_data['_id'] = result.inserted_id
        
        return InterviewSession.serialize_session(session_data)
    
    @staticmethod
    def find_by_id(db, session_id):
        """Find session by ID"""
        try:
            session = db.interview_sessions.find_one({'_id': ObjectId(session_id)})
            return InterviewSession.serialize_session(session) if session else None
        except:
            return None
    
    @staticmethod
    def update_session(db, session_id, update_data):
        """Update session data"""
        update_data['updated_at'] = datetime.utcnow()
        
        result = db.interview_sessions.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': update_data}
        )
        
        return result.modified_count > 0
    
    @staticmethod
    def serialize_session(session):
        """Convert session document to JSON-serializable format"""
        if not session:
            return None
        
        session['id'] = str(session['_id'])
        del session['_id']
        
        if 'created_at' in session:
            session['created_at'] = session['created_at'].isoformat()
        if 'updated_at' in session:
            session['updated_at'] = session['updated_at'].isoformat()
        
        return session


class InterviewReport:
    """Interview report model for MongoDB"""
    
    @staticmethod
    def create_report(db, report_data):
        """Create a new interview report"""
        report_data['created_at'] = datetime.utcnow()
        
        result = db.interview_reports.insert_one(report_data)
        report_data['_id'] = result.inserted_id
        
        return InterviewReport.serialize_report(report_data)
    
    @staticmethod
    def find_by_session(db, session_id):
        """Find report by session ID"""
        report = db.interview_reports.find_one({'session_id': session_id})
        return InterviewReport.serialize_report(report) if report else None
    
    @staticmethod
    def serialize_report(report):
        """Convert report document to JSON-serializable format"""
        if not report:
            return None
        
        report['id'] = str(report['_id'])
        del report['_id']
        
        if 'created_at' in report:
            report['created_at'] = report['created_at'].isoformat()
        
        return report