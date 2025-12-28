"""
Resume analysis routes with NLP and FAANG matching
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from models.database import get_db
from utils.resume_parser import parse_resume, extract_skills_with_spacy
from utils.nlp_matcher import calculate_all_company_matches, generate_suggestions, extract_experience_level

resume_bp = Blueprint('resume', __name__, url_prefix='/api/resume')

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_RESUME_EXTENSIONS']


@resume_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_resume():
    """
    Upload and parse resume
    
    Returns:
    {
        "match_score": 85,
        "matched_skills": ["Python", "System Design"],
        "missing_skills": ["Machine Learning", "Leadership"],
        "suggestions": "Add ML project with measurable outcomes.",
        "resume_id": "...",
        "extracted_info": {...}
    }
    """
    try:
        user_id = get_jwt_identity()
        
        if 'resume' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['resume']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({
                'error': 'Invalid file type',
                'message': 'Only PDF and DOCX files are allowed'
            }), 400
        
        # Get target company from form data
        target_company = request.form.get('targetCompany', 'General')
        target_role = request.form.get('targetRole', 'Software Engineer')
        
        # Create user directory
        user_upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'resumes', user_id)
        os.makedirs(user_upload_dir, exist_ok=True)
        
        # Save file with timestamp
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower()
        new_filename = f"{timestamp}.{ext}"
        filepath = os.path.join(user_upload_dir, new_filename)
        
        file.save(filepath)
        
        # Parse resume
        try:
            parsed_data = parse_resume(filepath)
            extracted_text = parsed_data['extracted_text']
        except Exception as e:
            return jsonify({
                'error': 'Failed to parse resume',
                'message': str(e)
            }), 400
        
        # Extract skills using spaCy NLP
        try:
            skills = extract_skills_with_spacy(extracted_text)
        except Exception as e:
            # Fallback to basic skill extraction
            skills = parsed_data.get('skills', [])

        # Validate resume has minimum skills
        if not skills or len(skills) < 2:
            return jsonify({
                'error': 'Invalid resume',
                'message': 'Resume must contain at least 2 technical skills. Please ensure your resume includes relevant programming languages, frameworks, or technical skills.'
            }), 400

        # Calculate FAANG company matches based on extracted skills
        try:
            matches = calculate_all_company_matches(extracted_text, skills)

            # Get specific company match if target is specified
            if target_company in matches['matches']:
                company_match = matches['matches'][target_company]
            else:
                company_match = matches['matches'][matches['best_match']]
                target_company = matches['best_match']

            # Extract experience level
            experience_level = extract_experience_level(extracted_text)

            # Generate suggestions based on actual skills and gaps
            suggestions = generate_suggestions(company_match)

        except Exception as e:
            return jsonify({
                'error': 'Failed to analyze resume',
                'message': str(e)
            }), 500
        
        # Save to database
        db = get_db().db
        
        resume_data = {
            'user_id': user_id,
            'file_path': filepath,
            'file_name': filename,
            'extracted_text': extracted_text,
            'target_company': target_company,
            'target_role': target_role,
            'parsed_info': {
                'name': parsed_data.get('name'),
                'email': parsed_data.get('email'),
                'phone': parsed_data.get('phone'),
                'links': parsed_data.get('links', []),
                'education_keywords': parsed_data.get('education_keywords', []),
                'experience_years': parsed_data.get('experience_years', 0)
            },
            'analysis': {
                'skills_extracted': skills,
                'experience_level': experience_level,
                'faang_matches': matches['matches'],
                'best_match_company': matches['best_match'],
                'best_match_score': matches['best_score']
            },
            'created_at': datetime.utcnow()
        }
        
        result = db.resumes.insert_one(resume_data)
        resume_id = str(result.inserted_id)
        
        # Prepare response
        matched_skills = company_match['all_found_skills']
        missing_skills = company_match['missing_skills']
        match_score = int(company_match['score'])
        
        response = {
            'match_score': match_score,
            'matched_skills': matched_skills,
            'missing_skills': missing_skills,
            'suggestions': suggestions,
            'resume_id': resume_id,
            'extracted_info': {
                'name': parsed_data.get('name'),
                'email': parsed_data.get('email'),
                'phone': parsed_data.get('phone'),
                'experience_years': parsed_data.get('experience_years', 0),
                'experience_level': experience_level
            },
            'faang_matches': {
                company: {
                    'score': int(match['score']),
                    'found_skills': match['all_found_skills'],
                    'missing_skills': match['missing_skills'][:5]
                }
                for company, match in matches['matches'].items()
            },
            'target_company': target_company,
            'company_specific_feedback': {
                'score': match_score,
                'breakdown': company_match['breakdown'],
                'experience_level': experience_level,
                'suggestions': suggestions[:5]
            }
        }
        
        return jsonify(response), 201
        
    except Exception as e:
        return jsonify({
            'error': 'Upload failed',
            'message': str(e)
        }), 500


@resume_bp.route('/analyze/<resume_id>', methods=['GET'])
@jwt_required()
def get_analysis(resume_id):
    """Get resume analysis by ID"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        from bson import ObjectId
        
        resume = db.resumes.find_one({
            '_id': ObjectId(resume_id),
            'user_id': user_id
        })
        
        if not resume:
            return jsonify({'error': 'Resume not found'}), 404
        
        # Get target company match
        target_company = resume.get('target_company', 'Google')
        analysis = resume.get('analysis', {})
        faang_matches = analysis.get('faang_matches', {})
        
        if target_company in faang_matches:
            company_match = faang_matches[target_company]
        else:
            company_match = faang_matches.get(analysis.get('best_match_company', 'Google'), {})
        
        # Generate fresh suggestions
        suggestions = generate_suggestions(company_match)
        
        response = {
            'resume_id': resume_id,
            'match_score': int(company_match.get('score', 0)),
            'matched_skills': company_match.get('all_found_skills', []),
            'missing_skills': company_match.get('missing_skills', []),
            'suggestions': suggestions,
            'extracted_info': resume.get('parsed_info', {}),
            'faang_matches': {
                company: {
                    'score': int(match.get('score', 0)),
                    'found_skills': match.get('all_found_skills', []),
                    'missing_skills': match.get('missing_skills', [])[:5]
                }
                for company, match in faang_matches.items()
            },
            'target_company': target_company,
            'created_at': resume['created_at'].isoformat() if 'created_at' in resume else None
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get analysis',
            'message': str(e)
        }), 500


@resume_bp.route('/list', methods=['GET'])
@jwt_required()
def list_resumes():
    """Get user's resume list"""
    try:
        user_id = get_jwt_identity()
        db = get_db().db
        
        resumes = list(db.resumes.find(
            {'user_id': user_id}
        ).sort('created_at', -1).limit(10))
        
        # Serialize resumes
        result = []
        for resume in resumes:
            analysis = resume.get('analysis', {})
            result.append({
                'id': str(resume['_id']),
                'file_name': resume.get('file_name', 'Unknown'),
                'target_company': resume.get('target_company', 'General'),
                'target_role': resume.get('target_role', 'Software Engineer'),
                'match_score': int(analysis.get('best_match_score', 0)),
                'best_match_company': analysis.get('best_match_company', 'Unknown'),
                'created_at': resume['created_at'].isoformat() if 'created_at' in resume else None
            })
        
        return jsonify({
            'resumes': result,
            'total': len(result)
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to list resumes',
            'message': str(e)
        }), 500
