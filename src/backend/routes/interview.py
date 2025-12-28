from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from models.database import get_db
from models.interview_model import InterviewSession, InterviewReport
from services.voice_analysis import analyze_audio_file, transcribe_audio, analyze_transcript, calculate_voice_score

interview_bp = Blueprint('interview', __name__, url_prefix='/api/interview')

UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'uploads')
ALLOWED_MEDIA_EXTENSIONS = {'mp4', 'wav', 'mp3', 'webm', 'm4a'}

def allowed_media_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_MEDIA_EXTENSIONS


@interview_bp.route('/start', methods=['POST'])
@jwt_required()
def start_session():
    """Start a new mock interview session"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        session_data = {
            'user_id': user_id,
            'interview_type': data.get('interview_type', 'behavioral'),  # behavioral, technical, system_design
            'company': data.get('company', 'General'),
            'questions': data.get('questions', []),
            'duration_minutes': data.get('duration_minutes', 30)
        }
        
        db = get_db().db
        session = InterviewSession.create_session(db, session_data)
        
        return jsonify({
            'message': 'Interview session started',
            'session_id': session['id'],
            'session': session
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@interview_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_media():
    """Upload audio/video for interview session"""
    try:
        user_id = get_jwt_identity()
        
        if 'media' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['media']
        session_id = request.form.get('session_id')
        
        if not session_id:
            return jsonify({'error': 'session_id is required'}), 400
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_media_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Verify session belongs to user
        db = get_db().db
        session = InterviewSession.find_by_id(db, session_id)
        
        if not session or session['user_id'] != user_id:
            return jsonify({'error': 'Session not found'}), 404
        
        # Create directory
        interview_dir = os.path.join(UPLOAD_FOLDER, 'interviews', user_id, session_id)
        os.makedirs(interview_dir, exist_ok=True)
        
        # Save file
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower()
        new_filename = f"{timestamp}.{ext}"
        filepath = os.path.join(interview_dir, new_filename)
        
        file.save(filepath)
        
        # Determine file type
        media_type = 'video' if ext in ['mp4', 'webm'] else 'audio'
        
        # Update session
        update_data = {}
        if media_type == 'video':
            update_data['video_path'] = filepath
        else:
            update_data['audio_path'] = filepath
        
        InterviewSession.update_session(db, session_id, update_data)
        
        return jsonify({
            'message': f'{media_type.capitalize()} uploaded successfully',
            'file_path': filepath,
            'media_type': media_type
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@interview_bp.route('/analyze', methods=['POST'])
@jwt_required()
def analyze_interview():
    """Analyze interview session and generate report"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        session_id = data.get('session_id')
        
        if not session_id:
            return jsonify({'error': 'session_id is required'}), 400
        
        db = get_db().db
        session = InterviewSession.find_by_id(db, session_id)
        
        if not session or session['user_id'] != user_id:
            return jsonify({'error': 'Session not found'}), 404
        
        # Get audio file path
        audio_path = session.get('audio_path')
        
        if not audio_path or not os.path.exists(audio_path):
            return jsonify({'error': 'Audio file not found'}), 404
        
        # Analyze audio
        audio_analysis = analyze_audio_file(audio_path)
        
        # Transcribe audio
        transcript = transcribe_audio(audio_path, use_whisper_api=False)
        
        # Analyze transcript
        transcript_analysis = analyze_transcript(transcript)
        
        # Calculate scores
        voice_score = calculate_voice_score(audio_analysis, transcript_analysis)
        
        # Behavior metrics (placeholder - would use video analysis)
        behavior_metrics = {
            'eye_contact_score': 75,  # Placeholder
            'posture_score': 80,
            'confidence_score': 70,
            'note': 'Video analysis requires additional processing'
        }
        
        # Generate overall assessment
        overall_score = (
            voice_score['overall_score'] * 0.60 +
            behavior_metrics['confidence_score'] * 0.40
        )
        
        # Generate suggestions
        suggestions = []
        
        if voice_score['words_per_minute'] < 120:
            suggestions.append("Try to speak a bit faster. Aim for 120-150 words per minute.")
        elif voice_score['words_per_minute'] > 150:
            suggestions.append("Slow down your speaking pace. Aim for 120-150 words per minute.")
        
        if transcript_analysis['filler_percentage'] > 5:
            suggestions.append(f"Reduce filler words (um, uh, like). You used them {transcript_analysis['filler_word_count']} times.")
        
        if transcript_analysis['star_method_score'] < 0.5:
            suggestions.append("Use the STAR method more consistently: Situation, Task, Action, Result.")
        
        if not transcript_analysis['has_metrics']:
            suggestions.append("Add specific metrics and numbers to your answers (e.g., '40% improvement', '1M users').")
        
        if transcript_analysis['technical_keyword_count'] < 3:
            suggestions.append("Include more technical terminology relevant to the role.")
        
        # Create report
        report_data = {
            'user_id': user_id,
            'session_id': session_id,
            'transcript': transcript,
            'audio_analysis': audio_analysis,
            'transcript_analysis': transcript_analysis,
            'voice_score': voice_score,
            'behavior_metrics': behavior_metrics,
            'overall_score': round(overall_score, 2),
            'suggestions': suggestions
        }
        
        report = InterviewReport.create_report(db, report_data)
        
        # Update session status
        InterviewSession.update_session(db, session_id, {
            'status': 'completed',
            'report_id': report['id']
        })
        
        return jsonify({
            'message': 'Interview analyzed successfully',
            'report': report
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@interview_bp.route('/<session_id>/report', methods=['GET'])
@jwt_required()
def get_report(session_id):
    """Get interview report for a session"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        # Verify session belongs to user
        session = InterviewSession.find_by_id(db, session_id)
        
        if not session or session['user_id'] != user_id:
            return jsonify({'error': 'Session not found'}), 404
        
        # Get report
        report = InterviewReport.find_by_session(db, session_id)
        
        if not report:
            return jsonify({'error': 'Report not found'}), 404
        
        return jsonify({
            'report': report,
            'session': session
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@interview_bp.route('/history', methods=['GET'])
@jwt_required()
def get_history():
    """Get user's interview history"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        sessions = list(db.interview_sessions.find(
            {'user_id': user_id}
        ).sort('created_at', -1).limit(20))
        
        # Serialize sessions
        for session in sessions:
            session['id'] = str(session['_id'])
            del session['_id']
            if 'created_at' in session:
                session['created_at'] = session['created_at'].isoformat()
            if 'updated_at' in session:
                session['updated_at'] = session['updated_at'].isoformat()
        
        return jsonify({
            'sessions': sessions
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500