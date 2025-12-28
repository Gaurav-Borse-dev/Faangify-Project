from datetime import datetime
from bson import ObjectId
import bcrypt

class User:
    """User model for MongoDB"""
    
    @staticmethod
    def create_user(db, user_data):
        """Create a new user"""
        # Hash password
        if 'password' in user_data:
            hashed_password = bcrypt.hashpw(
                user_data['password'].encode('utf-8'),
                bcrypt.gensalt()
            )
            user_data['password'] = hashed_password.decode('utf-8')
        
        # Add timestamps
        user_data['created_at'] = datetime.utcnow()
        user_data['updated_at'] = datetime.utcnow()
        
        # Initialize user stats
        user_data['level'] = user_data.get('level', 1)
        user_data['xp'] = user_data.get('xp', 0)
        user_data['streak'] = user_data.get('streak', 0)
        user_data['achievements'] = user_data.get('achievements', [])
        user_data['completed_challenges'] = user_data.get('completed_challenges', 0)
        
        # Insert user
        result = db.users.insert_one(user_data)
        user_data['_id'] = result.inserted_id
        
        return User.serialize_user(user_data)
    
    @staticmethod
    def find_by_email(db, email):
        """Find user by email"""
        user = db.users.find_one({'email': email})
        return User.serialize_user(user) if user else None

    @staticmethod
    def find_by_contact(db, contact):
        """Find user by email or phone"""
        user = db.users.find_one({'$or': [{'email': contact}, {'phone': contact}]})
        return User.serialize_user(user) if user else None
    
    @staticmethod
    def find_by_id(db, user_id):
        """Find user by ID"""
        try:
            user = db.users.find_one({'_id': ObjectId(user_id)})
            return User.serialize_user(user) if user else None
        except:
            return None
    
    @staticmethod
    def update_user(db, user_id, update_data):
        """Update user data"""
        update_data['updated_at'] = datetime.utcnow()
        
        result = db.users.update_one(
            {'_id': ObjectId(user_id)},
            {'$set': update_data}
        )
        
        return result.modified_count > 0
    
    @staticmethod
    def verify_password(stored_password, provided_password):
        """Verify user password"""
        return bcrypt.checkpw(
            provided_password.encode('utf-8'),
            stored_password.encode('utf-8')
        )
    
    @staticmethod
    def serialize_user(user):
        """Convert user document to JSON-serializable format"""
        if not user:
            return None
        
        user['id'] = str(user['_id'])
        del user['_id']
        
        # Remove sensitive data
        if 'password' in user:
            del user['password']
        
        # Convert datetime to ISO format
        if 'created_at' in user:
            user['created_at'] = user['created_at'].isoformat()
        if 'updated_at' in user:
            user['updated_at'] = user['updated_at'].isoformat()
        
        return user
    
    @staticmethod
    def add_xp(db, user_id, xp_amount):
        """Add XP to user and level up if necessary"""
        user = User.find_by_id(db, user_id)
        if not user:
            return None
        
        new_xp = user.get('xp', 0) + xp_amount
        new_level = user.get('level', 1)
        
        # Level up logic (1000 XP per level)
        while new_xp >= new_level * 1000:
            new_xp -= new_level * 1000
            new_level += 1
        
        User.update_user(db, user_id, {
            'xp': new_xp,
            'level': new_level
        })
        
        return {'level': new_level, 'xp': new_xp}
    
    @staticmethod
    def update_streak(db, user_id):
        """Update user's daily streak"""
        user = User.find_by_id(db, user_id)
        if not user:
            return None
        
        last_activity = user.get('last_activity_date')
        current_date = datetime.utcnow().date()
        
        if last_activity:
            last_date = datetime.fromisoformat(last_activity).date()
            days_diff = (current_date - last_date).days
            
            if days_diff == 1:
                # Continue streak
                new_streak = user.get('streak', 0) + 1
            elif days_diff == 0:
                # Same day, no change
                new_streak = user.get('streak', 0)
            else:
                # Streak broken
                new_streak = 1
        else:
            # First activity
            new_streak = 1
        
        User.update_user(db, user_id, {
            'streak': new_streak,
            'last_activity_date': current_date.isoformat()
        })
        
        return new_streak
