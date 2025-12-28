"""
OAuth2 authentication flows for Google and GitHub
"""
import os
import requests
from typing import Dict, Optional
from urllib.parse import urlencode

# OAuth Configuration
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
GOOGLE_REDIRECT_URI = os.getenv('GOOGLE_REDIRECT_URI')

GITHUB_CLIENT_ID = os.getenv('GITHUB_CLIENT_ID')
GITHUB_CLIENT_SECRET = os.getenv('GITHUB_CLIENT_SECRET')
GITHUB_REDIRECT_URI = os.getenv('GITHUB_REDIRECT_URI')


def get_google_auth_url() -> str:
    """
    Generate Google OAuth2 authorization URL
    
    Returns:
        Authorization URL for Google OAuth
    """
    params = {
        'client_id': GOOGLE_CLIENT_ID,
        'redirect_uri': GOOGLE_REDIRECT_URI,
        'response_type': 'code',
        'scope': 'openid email profile',
        'access_type': 'offline',
        'prompt': 'consent'
    }
    
    base_url = 'https://accounts.google.com/o/oauth2/v2/auth'
    return f"{base_url}?{urlencode(params)}"


def exchange_google_code(code: str) -> Optional[Dict]:
    """
    Exchange Google authorization code for access token
    
    Args:
        code: Authorization code from Google
    
    Returns:
        Dictionary with access token and user info, or None on error
    """
    token_url = 'https://oauth2.googleapis.com/token'
    
    data = {
        'code': code,
        'client_id': GOOGLE_CLIENT_ID,
        'client_secret': GOOGLE_CLIENT_SECRET,
        'redirect_uri': GOOGLE_REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    
    try:
        # Exchange code for token
        response = requests.post(token_url, data=data, timeout=10)
        response.raise_for_status()
        token_data = response.json()
        
        access_token = token_data.get('access_token')
        
        # Get user info
        user_info_url = 'https://www.googleapis.com/oauth2/v2/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        
        user_response = requests.get(user_info_url, headers=headers, timeout=10)
        user_response.raise_for_status()
        user_data = user_response.json()
        
        return {
            'email': user_data.get('email'),
            'name': user_data.get('name'),
            'picture': user_data.get('picture'),
            'provider': 'google',
            'provider_id': user_data.get('id')
        }
        
    except requests.exceptions.RequestException as e:
        print(f"Google OAuth error: {e}")
        return None


def get_github_auth_url() -> str:
    """
    Generate GitHub OAuth authorization URL
    
    Returns:
        Authorization URL for GitHub OAuth
    """
    params = {
        'client_id': GITHUB_CLIENT_ID,
        'redirect_uri': GITHUB_REDIRECT_URI,
        'scope': 'user:email',
        'state': 'random_state_string'  # Should be random in production
    }
    
    base_url = 'https://github.com/login/oauth/authorize'
    return f"{base_url}?{urlencode(params)}"


def exchange_github_code(code: str) -> Optional[Dict]:
    """
    Exchange GitHub authorization code for access token
    
    Args:
        code: Authorization code from GitHub
    
    Returns:
        Dictionary with access token and user info, or None on error
    """
    token_url = 'https://github.com/login/oauth/access_token'
    
    data = {
        'client_id': GITHUB_CLIENT_ID,
        'client_secret': GITHUB_CLIENT_SECRET,
        'code': code,
        'redirect_uri': GITHUB_REDIRECT_URI
    }
    
    headers = {'Accept': 'application/json'}
    
    try:
        # Exchange code for token
        response = requests.post(token_url, data=data, headers=headers, timeout=10)
        response.raise_for_status()
        token_data = response.json()
        
        access_token = token_data.get('access_token')
        
        # Get user info
        user_info_url = 'https://api.github.com/user'
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json'
        }
        
        user_response = requests.get(user_info_url, headers=headers, timeout=10)
        user_response.raise_for_status()
        user_data = user_response.json()
        
        # Get email if not in profile
        email = user_data.get('email')
        if not email:
            email_url = 'https://api.github.com/user/emails'
            email_response = requests.get(email_url, headers=headers, timeout=10)
            email_response.raise_for_status()
            emails = email_response.json()
            
            # Get primary email
            for email_data in emails:
                if email_data.get('primary'):
                    email = email_data.get('email')
                    break
        
        return {
            'email': email,
            'name': user_data.get('name') or user_data.get('login'),
            'picture': user_data.get('avatar_url'),
            'provider': 'github',
            'provider_id': str(user_data.get('id'))
        }
        
    except requests.exceptions.RequestException as e:
        print(f"GitHub OAuth error: {e}")
        return None