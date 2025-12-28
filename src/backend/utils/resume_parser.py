"""
Resume parser for extracting text and information from PDF and DOCX files
"""
import os
import re
from typing import Dict, List, Optional
import PyPDF2
from docx import Document
from pdfminer.high_level import extract_text as pdf_extract_text


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF file
    
    Args:
        file_path: Path to PDF file
    
    Returns:
        Extracted text content
    """
    try:
        # Try PyPDF2 first (faster)
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        
        # If PyPDF2 didn't get much text, try pdfminer
        if len(text.strip()) < 100:
            text = pdf_extract_text(file_path)
        
        return text.strip()
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
        return ""


def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text from DOCX file
    
    Args:
        file_path: Path to DOCX file
    
    Returns:
        Extracted text content
    """
    try:
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text.strip()
    except Exception as e:
        print(f"Error extracting DOCX text: {e}")
        return ""


def extract_text(file_path: str) -> str:
    """
    Extract text from resume file (PDF or DOCX)
    
    Args:
        file_path: Path to resume file
    
    Returns:
        Extracted text content
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        return extract_text_from_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def extract_email(text: str) -> Optional[str]:
    """Extract email address from text"""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    matches = re.findall(email_pattern, text)
    return matches[0] if matches else None


def extract_phone(text: str) -> Optional[str]:
    """Extract phone number from text"""
    phone_patterns = [
        r'\+?1?\s*\(?(\d{3})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})',
        r'\+?(\d{1,3})[\s.-]?(\d{3,4})[\s.-]?(\d{4})',
    ]
    
    for pattern in phone_patterns:
        matches = re.findall(pattern, text)
        if matches:
            return ''.join(matches[0])
    
    return None


def extract_links(text: str) -> List[str]:
    """Extract URLs from text"""
    url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    return re.findall(url_pattern, text)


def extract_education_keywords(text: str) -> List[str]:
    """Extract education-related keywords"""
    education_keywords = [
        'bachelor', 'master', 'phd', 'doctorate', 'diploma', 'degree',
        'bs', 'ba', 'ms', 'ma', 'mba', 'btech', 'mtech',
        'university', 'college', 'institute', 'school',
        'computer science', 'software engineering', 'information technology',
        'electrical engineering', 'mathematics', 'physics'
    ]
    
    text_lower = text.lower()
    found_keywords = []
    
    for keyword in education_keywords:
        if keyword in text_lower:
            found_keywords.append(keyword)
    
    return found_keywords


def estimate_experience_years(text: str) -> int:
    """
    Estimate years of experience from resume text
    
    Args:
        text: Resume text
    
    Returns:
        Estimated years of experience
    """
    text_lower = text.lower()
    
    # Look for explicit year mentions
    year_patterns = [
        r'(\d+)\+?\s*years?\s+(?:of\s+)?experience',
        r'experience[:\s]+(\d+)\+?\s*years?',
        r'(\d+)\s+years?\s+in\s+(?:software|development|engineering)',
    ]
    
    for pattern in year_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            try:
                return int(matches[0])
            except:
                pass
    
    # Count year ranges in work experience
    year_range_pattern = r'(19|20)\d{2}\s*[-–—]\s*(19|20)\d{2}|present|current'
    ranges = re.findall(year_range_pattern, text_lower)
    
    if ranges:
        # Rough estimate: 2 years per job listing
        return min(len(ranges) * 2, 15)
    
    # Default to 0 if no clear indication
    return 0


def extract_skills_with_spacy(text: str) -> List[str]:
    """
    Extract skills using spaCy NLP
    
    Args:
        text: Resume text
    
    Returns:
        List of extracted skills
    """
    try:
        import spacy
        
        # Load spaCy model
        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            # Model not found, return basic skills
            return extract_basic_skills(text)
        
        doc = nlp(text.lower())
        
        # Common tech skills and keywords
        tech_skills = [
            'python', 'java', 'javascript', 'c++', 'c#', 'ruby', 'go', 'rust', 'swift', 'kotlin',
            'react', 'angular', 'vue', 'node.js', 'django', 'flask', 'spring', 'express',
            'mongodb', 'postgresql', 'mysql', 'redis', 'cassandra', 'dynamodb',
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
            'git', 'jenkins', 'ci/cd', 'agile', 'scrum',
            'machine learning', 'deep learning', 'nlp', 'computer vision',
            'data structures', 'algorithms', 'system design', 'microservices',
            'rest api', 'graphql', 'websockets'
        ]
        
        found_skills = set()
        text_lower = text.lower()
        
        # Extract skills from text
        for skill in tech_skills:
            if skill in text_lower:
                found_skills.add(skill.title())
        
        # Extract entities that might be skills
        for ent in doc.ents:
            if ent.label_ in ['PRODUCT', 'ORG', 'LANGUAGE']:
                if len(ent.text) > 2 and ent.text.lower() in text_lower:
                    found_skills.add(ent.text.title())
        
        # Extract noun chunks that might be skills
        for chunk in doc.noun_chunks:
            chunk_text = chunk.text.strip()
            if 2 < len(chunk_text) < 30 and chunk_text in text_lower:
                for skill in tech_skills:
                    if skill in chunk_text:
                        found_skills.add(chunk_text.title())
        
        return list(found_skills)
        
    except Exception as e:
        print(f"spaCy extraction failed: {e}")
        return extract_basic_skills(text)


def extract_basic_skills(text: str) -> List[str]:
    """Fallback skill extraction without spaCy"""
    tech_keywords = [
        'python', 'java', 'javascript', 'c++', 'react', 'node.js', 'docker', 'kubernetes',
        'aws', 'git', 'sql', 'mongodb', 'machine learning', 'system design'
    ]
    
    found_skills = []
    text_lower = text.lower()
    
    for skill in tech_keywords:
        if skill in text_lower:
            found_skills.append(skill.title())
    
    return found_skills


def parse_resume(file_path: str) -> Dict:
    """
    Parse resume and extract structured information
    
    Args:
        file_path: Path to resume file
    
    Returns:
        Dictionary with parsed resume data
    """
    text = extract_text(file_path)
    
    if not text:
        raise ValueError("Could not extract text from resume")
    
    # Extract basic information
    email = extract_email(text)
    phone = extract_phone(text)
    links = extract_links(text)
    education = extract_education_keywords(text)
    experience_years = estimate_experience_years(text)
    
    # Extract name (usually in first few lines)
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    name = lines[0] if lines else "Unknown"
    
    # Extract skills
    skills = extract_skills_with_spacy(text)
    
    return {
        'extracted_text': text,
        'name': name,
        'email': email,
        'phone': phone,
        'links': links,
        'skills': skills,
        'education_keywords': education,
        'experience_years': experience_years,
        'word_count': len(text.split()),
        'char_count': len(text)
    }