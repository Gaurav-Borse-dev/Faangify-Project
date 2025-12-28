"""
NLP-based skill matching and FAANG company scoring
"""
import re
from typing import Dict, List, Set
from collections import Counter

# Comprehensive skill sets for FAANG companies
FAANG_SKILL_SETS = {
    'Google': {
        'core_languages': ['python', 'java', 'c++', 'go', 'javascript'],
        'frameworks': ['tensorflow', 'pytorch', 'angular', 'react', 'spring'],
        'databases': ['bigtable', 'spanner', 'sql', 'nosql', 'mongodb'],
        'cloud': ['gcp', 'google cloud', 'kubernetes', 'docker'],
        'concepts': [
            'machine learning', 'deep learning', 'distributed systems',
            'algorithms', 'data structures', 'system design', 'scalability',
            'microservices', 'api design', 'rest', 'grpc'
        ],
        'tools': ['git', 'linux', 'bash', 'ci/cd', 'jenkins']
    },
    'Meta': {
        'core_languages': ['python', 'c++', 'java', 'javascript', 'php', 'hack'],
        'frameworks': ['react', 'react native', 'pytorch', 'graphql', 'relay'],
        'databases': ['mysql', 'cassandra', 'memcached', 'redis'],
        'cloud': ['aws', 'docker', 'kubernetes'],
        'concepts': [
            'machine learning', 'social networks', 'graph algorithms',
            'distributed systems', 'real-time systems', 'scalability',
            'performance optimization', 'mobile development'
        ],
        'tools': ['git', 'mercurial', 'buck', 'jest']
    },
    'Amazon': {
        'core_languages': ['java', 'python', 'c++', 'javascript', 'ruby'],
        'frameworks': ['spring', 'django', 'react', 'angular', 'node.js'],
        'databases': ['dynamodb', 'rds', 'aurora', 'sql', 'nosql'],
        'cloud': ['aws', 'ec2', 's3', 'lambda', 'cloudformation', 'eks'],
        'concepts': [
            'distributed systems', 'microservices', 'scalability',
            'e-commerce', 'inventory management', 'logistics',
            'system design', 'api design', 'restful services'
        ],
        'tools': ['git', 'jenkins', 'terraform', 'ansible']
    },
    'Apple': {
        'core_languages': ['swift', 'objective-c', 'c++', 'python', 'java'],
        'frameworks': ['uikit', 'swiftui', 'core data', 'combine', 'metal'],
        'databases': ['core data', 'sqlite', 'realm'],
        'cloud': ['icloud', 'aws', 'cloudkit'],
        'concepts': [
            'ios development', 'macos development', 'mobile architecture',
            'ui/ux design', 'performance optimization', 'memory management',
            'hardware integration', 'security', 'privacy'
        ],
        'tools': ['xcode', 'instruments', 'git', 'fastlane']
    },
    'Netflix': {
        'core_languages': ['java', 'javascript', 'python', 'scala', 'go'],
        'frameworks': ['spring boot', 'react', 'node.js', 'zuul', 'hystrix'],
        'databases': ['cassandra', 'mysql', 'elasticsearch', 'redis'],
        'cloud': ['aws', 'microservices', 'kubernetes', 'docker'],
        'concepts': [
            'streaming', 'video encoding', 'cdn', 'content delivery',
            'recommendation systems', 'machine learning', 'scalability',
            'distributed systems', 'chaos engineering', 'observability'
        ],
        'tools': ['spinnaker', 'atlas', 'git', 'gradle']
    }
}

# General technical skills
GENERAL_SKILLS = [
    'algorithms', 'data structures', 'system design', 'object-oriented programming',
    'functional programming', 'testing', 'debugging', 'agile', 'scrum',
    'rest api', 'graphql', 'websockets', 'authentication', 'authorization',
    'ci/cd', 'version control', 'git', 'docker', 'kubernetes',
    'sql', 'nosql', 'caching', 'load balancing', 'monitoring'
]

# Experience level indicators
EXPERIENCE_INDICATORS = {
    'senior': ['senior', 'lead', 'principal', 'staff', 'architect', 'manager'],
    'mid': ['engineer', 'developer', 'specialist', 'analyst'],
    'junior': ['junior', 'associate', 'intern', 'trainee', 'entry-level']
}


def normalize_text(text: str) -> str:
    """Normalize text for comparison"""
    return re.sub(r'[^a-z0-9\s]', '', text.lower())


def extract_skills(text: str, skill_list: List[str]) -> Set[str]:
    """Extract skills from text based on skill list"""
    normalized_text = normalize_text(text)
    found_skills = set()
    
    for skill in skill_list:
        normalized_skill = normalize_text(skill)
        # Check for whole word match
        pattern = r'\b' + re.escape(normalized_skill) + r'\b'
        if re.search(pattern, normalized_text):
            found_skills.add(skill)
    
    return found_skills


def calculate_company_match(resume_text: str, company: str, extracted_skills: List[str] = None) -> Dict:
    """
    Calculate match score for a specific FAANG company

    Args:
        resume_text: Extracted resume text
        company: Company name (Google, Meta, Amazon, Apple, Netflix)
        extracted_skills: List of skills extracted from resume (optional)

    Returns:
        Dictionary with match score and details
    """
    if company not in FAANG_SKILL_SETS:
        return {
            'score': 0,
            'error': f'Unknown company: {company}'
        }

    company_skills = FAANG_SKILL_SETS[company]
    resume_text_lower = normalize_text(resume_text)

    # Extract skills from resume
    found_languages = extract_skills(resume_text, company_skills['core_languages'])
    found_frameworks = extract_skills(resume_text, company_skills['frameworks'])
    found_databases = extract_skills(resume_text, company_skills['databases'])
    found_cloud = extract_skills(resume_text, company_skills['cloud'])
    found_concepts = extract_skills(resume_text, company_skills['concepts'])
    found_tools = extract_skills(resume_text, company_skills['tools'])
    found_general = extract_skills(resume_text, GENERAL_SKILLS)

    # If extracted skills are provided, boost matching for those skills
    if extracted_skills:
        extracted_skills_lower = [skill.lower() for skill in extracted_skills]
        # Add extracted skills to found sets if they match company requirements
        for skill in extracted_skills_lower:
            skill_title = skill.title()
            if any(skill in s.lower() or s.lower() in skill for s in company_skills['core_languages']):
                found_languages.add(skill_title)
            if any(skill in s.lower() or s.lower() in skill for s in company_skills['frameworks']):
                found_frameworks.add(skill_title)
            if any(skill in s.lower() or s.lower() in skill for s in company_skills['databases']):
                found_databases.add(skill_title)
            if any(skill in s.lower() or s.lower() in skill for s in company_skills['cloud']):
                found_cloud.add(skill_title)
            if any(skill in s.lower() or s.lower() in skill for s in company_skills['concepts']):
                found_concepts.add(skill_title)
            if any(skill in s.lower() or s.lower() in skill for s in company_skills['tools']):
                found_tools.add(skill_title)

    # Calculate scores with better normalization
    language_score = min(len(found_languages) / max(len(company_skills['core_languages']), 1) * 100, 100)
    framework_score = min(len(found_frameworks) / max(len(company_skills['frameworks']), 1) * 100, 100)
    database_score = min(len(found_databases) / max(len(company_skills['databases']), 1) * 100, 100)
    cloud_score = min(len(found_cloud) / max(len(company_skills['cloud']), 1) * 100, 100)
    concept_score = min(len(found_concepts) / max(len(company_skills['concepts']), 1) * 100, 100)
    tool_score = min(len(found_tools) / max(len(company_skills['tools']), 1) * 100, 100)
    general_score = min(len(found_general) / max(len(GENERAL_SKILLS), 1) * 100, 100)

    # Add randomness to break ties and make results more varied
    import random
    random.seed(hash(resume_text + company) % 10000)  # Deterministic but varied
    variation = random.uniform(-5, 5)  # Add small random variation

    # Weighted average with dynamic weighting based on extracted skills
    if extracted_skills and len(extracted_skills) > 0:
        # Increase weight for categories where user has skills
        language_weight = 0.30 if found_languages else 0.20
        framework_weight = 0.20 if found_frameworks else 0.15
        concept_weight = 0.30 if found_concepts else 0.25
        cloud_weight = 0.10 if found_cloud else 0.08
        database_weight = 0.08 if found_databases else 0.06
        tool_weight = 0.02 if found_tools else 0.01
        general_weight = 0.00  # Reduce general weight when we have specific skills
    else:
        # Default weights
        language_weight = 0.25
        framework_weight = 0.15
        database_weight = 0.10
        cloud_weight = 0.10
        concept_weight = 0.25
        tool_weight = 0.05
        general_weight = 0.10

    total_score = (
        language_score * language_weight +
        framework_score * framework_weight +
        database_score * database_weight +
        cloud_score * cloud_weight +
        concept_score * concept_weight +
        tool_score * tool_weight +
        general_score * general_weight
    ) + variation

    # Ensure score stays within 0-100 range
    total_score = max(0, min(100, total_score))

    # Find missing critical skills
    missing_languages = set(company_skills['core_languages'][:3]) - found_languages
    missing_concepts = set(company_skills['concepts'][:5]) - found_concepts
    missing_skills = list(missing_languages) + list(missing_concepts)

    # Determine experience level
    experience_level = 'mid'
    for level, indicators in EXPERIENCE_INDICATORS.items():
        for indicator in indicators:
            if indicator in resume_text_lower:
                experience_level = level
                break

    return {
        'company': company,
        'score': round(total_score, 2),
        'breakdown': {
            'languages': {
                'score': round(language_score, 2),
                'found': list(found_languages),
                'total': len(company_skills['core_languages'])
            },
            'frameworks': {
                'score': round(framework_score, 2),
                'found': list(found_frameworks),
                'total': len(company_skills['frameworks'])
            },
            'databases': {
                'score': round(database_score, 2),
                'found': list(found_databases),
                'total': len(company_skills['databases'])
            },
            'cloud': {
                'score': round(cloud_score, 2),
                'found': list(found_cloud),
                'total': len(company_skills['cloud'])
            },
            'concepts': {
                'score': round(concept_score, 2),
                'found': list(found_concepts),
                'total': len(company_skills['concepts'])
            },
            'tools': {
                'score': round(tool_score, 2),
                'found': list(found_tools),
                'total': len(company_skills['tools'])
            }
        },
        'missing_skills': missing_skills[:10],  # Top 10 missing skills
        'experience_level': experience_level,
        'all_found_skills': list(found_languages | found_frameworks | found_databases |
                                  found_cloud | found_concepts | found_tools | found_general)
    }


def calculate_all_company_matches(resume_text: str, extracted_skills: List[str] = None) -> Dict:
    """
    Calculate match scores for all FAANG companies

    Args:
        resume_text: Extracted resume text
        extracted_skills: List of skills extracted from resume (optional)

    Returns:
        Dictionary with scores for all companies
    """
    results = {}

    for company in FAANG_SKILL_SETS.keys():
        results[company] = calculate_company_match(resume_text, company, extracted_skills)

    # Sort by score
    sorted_companies = sorted(
        results.items(),
        key=lambda x: x[1]['score'],
        reverse=True
    )

    return {
        'matches': dict(sorted_companies),
        'best_match': sorted_companies[0][0] if sorted_companies else None,
        'best_score': sorted_companies[0][1]['score'] if sorted_companies else 0
    }


def extract_experience_level(resume_text: str) -> str:
    """
    Determine experience level from resume
    
    Args:
        resume_text: Resume text
    
    Returns:
        Experience level: 'Junior', 'Mid-Level', 'Senior', or 'Lead/Principal'
    """
    resume_lower = resume_text.lower()
    
    # Check for explicit titles
    if any(indicator in resume_lower for indicator in EXPERIENCE_INDICATORS['senior']):
        return 'Senior'
    elif any(indicator in resume_lower for indicator in EXPERIENCE_INDICATORS['junior']):
        return 'Junior'
    
    # Estimate from years of experience
    years = estimate_years_from_text(resume_text)
    
    if years >= 8:
        return 'Lead/Principal'
    elif years >= 5:
        return 'Senior'
    elif years >= 2:
        return 'Mid-Level'
    else:
        return 'Junior'


def estimate_years_from_text(text: str) -> int:
    """Estimate years of experience from text"""
    import re
    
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
    
    # Count year ranges
    year_range_pattern = r'(19|20)\d{2}\s*[-–—]\s*(?:(19|20)\d{2}|present|current)'
    ranges = re.findall(year_range_pattern, text_lower)
    
    if ranges:
        return min(len(ranges) * 2, 15)
    
    return 0


def generate_suggestions(company_match: Dict) -> List[str]:
    """
    Generate improvement suggestions based on company match
    
    Args:
        company_match: Company match result from calculate_company_match
    
    Returns:
        List of suggestion strings
    """
    suggestions = []
    company = company_match['company']
    score = company_match['score']
    missing_skills = company_match['missing_skills']
    breakdown = company_match['breakdown']
    
    # Overall score suggestions
    if score < 50:
        suggestions.append(
            f"Your resume shows a {score}% match with {company}. "
            "Focus on highlighting relevant technical skills and experience."
        )
    elif score < 70:
        suggestions.append(
            f"You have a moderate {score}% match with {company}. "
            "Add more specific projects and technologies to strengthen your profile."
        )
    else:
        suggestions.append(
            f"Excellent {score}% match with {company}! "
            "Your skills align well with their requirements."
        )
    
    # Language suggestions
    if breakdown['languages']['score'] < 50:
        suggestions.append(
            f"Add experience with {company}'s primary languages: "
            f"{', '.join(FAANG_SKILL_SETS[company]['core_languages'][:3])}."
        )
    
    # Concept suggestions
    if breakdown['concepts']['score'] < 60:
        suggestions.append(
            "Highlight more system design, algorithms, and architecture experience. "
            "Include metrics and scale in your project descriptions."
        )
    
    # Missing skills
    if missing_skills:
        suggestions.append(
            f"Consider adding these skills to your resume: {', '.join(missing_skills[:5])}."
        )
    
    # General tips
    suggestions.append(
        "Quantify your impact with specific metrics (e.g., 'reduced latency by 40%', 'scaled to 1M users')."
    )
    
    suggestions.append(
        f"Research {company}'s recent projects and technologies. "
        "Align your resume with their current tech stack."
    )
    
    return suggestions