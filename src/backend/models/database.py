from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime
import os

class Database:
    """MongoDB Database Connection Manager"""
    
    def __init__(self, uri, db_name):
        self.client = MongoClient(uri)
        self.db = self.client[db_name]
        self._create_indexes()
    
    def _create_indexes(self):
        """Create indexes for better query performance"""
        # Users collection indexes
        self.db.users.create_index([('email', ASCENDING)], unique=True)
        self.db.users.create_index([('created_at', DESCENDING)])
        
        # Progress collection indexes
        self.db.progress.create_index([('user_id', ASCENDING)])
        self.db.progress.create_index([('user_id', ASCENDING), ('question_id', ASCENDING)])
        
        # Bookmarks collection indexes
        self.db.bookmarks.create_index([('user_id', ASCENDING)])
        self.db.bookmarks.create_index([('user_id', ASCENDING), ('question_id', ASCENDING)], unique=True)
        
        # Study notes collection indexes
        self.db.study_notes.create_index([('user_id', ASCENDING)])
        self.db.study_notes.create_index([('created_at', DESCENDING)])
        
        # Flashcards collection indexes
        self.db.flashcards.create_index([('user_id', ASCENDING)])
        self.db.flashcards.create_index([('user_id', ASCENDING), ('deck_id', ASCENDING)])
        
        # Study sessions collection indexes
        self.db.study_sessions.create_index([('user_id', ASCENDING)])
        self.db.study_sessions.create_index([('user_id', ASCENDING), ('date', DESCENDING)])
        
        # Achievements collection indexes
        self.db.achievements.create_index([('user_id', ASCENDING)])
        
        # Mock interviews collection indexes
        self.db.mock_interviews.create_index([('user_id', ASCENDING)])
        self.db.mock_interviews.create_index([('created_at', DESCENDING)])
    
    def get_collection(self, collection_name):
        """Get a specific collection"""
        return self.db[collection_name]
    
    def close(self):
        """Close database connection"""
        self.client.close()

# Global database instance
db_instance = None

def init_db(app):
    """Initialize database with Flask app"""
    global db_instance
    db_instance = Database(
        app.config['MONGODB_URI'],
        app.config['MONGODB_DB_NAME']
    )
    return db_instance

def get_db():
    """Get database instance"""
    return db_instance
