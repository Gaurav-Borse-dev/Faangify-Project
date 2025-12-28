"""
Judge0 API Client for code execution and evaluation
"""
import os
import requests
import time
from typing import Dict, Optional

JUDGE0_URL = os.getenv('JUDGE0_API_URL', 'https://judge0-ce.p.rapidapi.com')
JUDGE0_API_KEY = os.getenv('JUDGE0_API_KEY')
JUDGE0_HOST = os.getenv('JUDGE0_HOST', 'judge0-ce.p.rapidapi.com')

# Language ID mapping for Judge0
LANGUAGE_IDS = {
    'python': 71,
    'javascript': 63,
    'java': 62,
    'cpp': 54,
    'c': 50,
    'csharp': 51,
    'ruby': 72,
    'go': 60,
    'rust': 73,
    'swift': 83,
    'kotlin': 78,
    'typescript': 74
}

def get_language_id(language: str) -> int:
    """Get Judge0 language ID from language name"""
    return LANGUAGE_IDS.get(language.lower(), 71)  # Default to Python


def submit_code(
    source_code: str,
    language: str,
    stdin: str = "",
    expected_output: Optional[str] = None,
    wait: bool = True,
    timeout: int = 30
) -> Dict:
    """
    Submit code to Judge0 for execution
    
    Args:
        source_code: The source code to execute
        language: Programming language (python, java, cpp, etc.)
        stdin: Standard input for the program
        expected_output: Expected output for comparison
        wait: Whether to wait for result (synchronous)
        timeout: Maximum wait time in seconds
    
    Returns:
        Dictionary containing execution results
    """
    if not JUDGE0_API_KEY:
        return {
            'success': False,
            'error': 'Judge0 API key not configured'
        }
    
    language_id = get_language_id(language)
    
    # Prepare submission
    submission_data = {
        'source_code': source_code,
        'language_id': language_id,
        'stdin': stdin
    }
    
    if expected_output:
        submission_data['expected_output'] = expected_output
    
    headers = {
        'content-type': 'application/json',
        'X-RapidAPI-Key': JUDGE0_API_KEY,
        'X-RapidAPI-Host': JUDGE0_HOST
    }
    
    try:
        # Submit code
        url = f"{JUDGE0_URL}/submissions"
        if wait:
            url += "?base64_encoded=false&wait=true"
        else:
            url += "?base64_encoded=false"
        
        response = requests.post(url, json=submission_data, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        result = response.json()
        
        if wait:
            return parse_result(result)
        else:
            # Return token for async retrieval
            return {
                'success': True,
                'token': result.get('token'),
                'message': 'Submission queued'
            }
            
    except requests.exceptions.Timeout:
        return {
            'success': False,
            'error': 'Request timeout',
            'status': 'timeout'
        }
    except requests.exceptions.RequestException as e:
        return {
            'success': False,
            'error': str(e),
            'status': 'error'
        }


def get_submission(token: str) -> Dict:
    """
    Retrieve submission result by token
    
    Args:
        token: Submission token from Judge0
    
    Returns:
        Dictionary containing execution results
    """
    if not JUDGE0_API_KEY:
        return {
            'success': False,
            'error': 'Judge0 API key not configured'
        }
    
    headers = {
        'X-RapidAPI-Key': JUDGE0_API_KEY,
        'X-RapidAPI-Host': JUDGE0_HOST
    }
    
    try:
        url = f"{JUDGE0_URL}/submissions/{token}?base64_encoded=false"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        return parse_result(result)
        
    except requests.exceptions.RequestException as e:
        return {
            'success': False,
            'error': str(e)
        }


def parse_result(result: Dict) -> Dict:
    """
    Parse Judge0 result into standardized format
    
    Args:
        result: Raw Judge0 result
    
    Returns:
        Standardized result dictionary
    """
    status_id = result.get('status', {}).get('id', 0)
    status_description = result.get('status', {}).get('description', 'Unknown')
    
    # Status IDs:
    # 1-2: In Queue/Processing
    # 3: Accepted
    # 4: Wrong Answer
    # 5: Time Limit Exceeded
    # 6: Compilation Error
    # 7-14: Various Runtime Errors
    
    parsed = {
        'success': status_id == 3,
        'status_id': status_id,
        'status': status_description,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
        'compile_output': result.get('compile_output', ''),
        'time': result.get('time', 0),
        'memory': result.get('memory', 0),
        'raw_result': result
    }
    
    # Add status-specific messages
    if status_id == 3:
        parsed['message'] = 'Accepted'
    elif status_id == 4:
        parsed['message'] = 'Wrong Answer'
        parsed['expected_output'] = result.get('expected_output', '')
    elif status_id == 5:
        parsed['message'] = 'Time Limit Exceeded'
    elif status_id == 6:
        parsed['message'] = 'Compilation Error'
        parsed['error'] = result.get('compile_output', 'Compilation failed')
    elif status_id in [7, 8, 9, 10, 11, 12]:
        parsed['message'] = 'Runtime Error'
        parsed['error'] = result.get('stderr', 'Runtime error occurred')
    elif status_id == 13:
        parsed['message'] = 'Internal Error'
    elif status_id == 14:
        parsed['message'] = 'Exec Format Error'
    else:
        parsed['message'] = status_description
    
    return parsed


def run_test_cases(
    source_code: str,
    language: str,
    test_cases: list
) -> Dict:
    """
    Run multiple test cases against submitted code
    
    Args:
        source_code: The source code to test
        language: Programming language
        test_cases: List of test case dictionaries with 'input' and 'expected_output'
    
    Returns:
        Dictionary with overall results and individual test results
    """
    results = {
        'passed': 0,
        'failed': 0,
        'total': len(test_cases),
        'test_results': []
    }
    
    for i, test_case in enumerate(test_cases):
        stdin = test_case.get('input', '')
        expected = test_case.get('expected_output', '')
        
        result = submit_code(
            source_code=source_code,
            language=language,
            stdin=stdin,
            expected_output=expected,
            wait=True
        )
        
        test_result = {
            'test_number': i + 1,
            'input': stdin,
            'expected_output': expected,
            'actual_output': result.get('stdout', ''),
            'passed': result.get('success', False),
            'time': result.get('time', 0),
            'memory': result.get('memory', 0),
            'status': result.get('status', 'Unknown')
        }
        
        if test_result['passed']:
            results['passed'] += 1
        else:
            results['failed'] += 1
            test_result['error'] = result.get('message', 'Test failed')
        
        results['test_results'].append(test_result)
    
    results['all_passed'] = results['passed'] == results['total']
    results['pass_percentage'] = (results['passed'] / results['total'] * 100) if results['total'] > 0 else 0
    
    return results