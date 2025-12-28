"""
Voice and audio analysis for mock interviews
"""
import os
import re
from typing import Dict, List
import numpy as np


def analyze_audio_file(file_path: str) -> Dict:
    """
    Analyze audio file for interview performance metrics
    
    Args:
        file_path: Path to audio file
    
    Returns:
        Dictionary with audio analysis metrics
    """
    try:
        import librosa
        
        # Load audio
        y, sr = librosa.load(file_path, sr=None)
        
        # Calculate duration
        duration = librosa.get_duration(y=y, sr=sr)
        
        # Analyze pitch
        pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
        pitch_values = []
        for t in range(pitches.shape[1]):
            index = magnitudes[:, t].argmax()
            pitch = pitches[index, t]
            if pitch > 0:
                pitch_values.append(pitch)
        
        avg_pitch = np.mean(pitch_values) if pitch_values else 0
        pitch_variance = np.var(pitch_values) if pitch_values else 0
        
        # Analyze tempo/speaking rate (approximate)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        
        # Analyze energy/volume
        rms = librosa.feature.rms(y=y)[0]
        avg_volume = np.mean(rms)
        
        # Detect pauses (silence detection)
        intervals = librosa.effects.split(y, top_db=20)
        num_pauses = len(intervals) - 1 if len(intervals) > 1 else 0
        
        return {
            'duration_seconds': float(duration),
            'average_pitch_hz': float(avg_pitch),
            'pitch_variance': float(pitch_variance),
            'tempo_bpm': float(tempo),
            'average_volume': float(avg_volume),
            'num_pauses': int(num_pauses),
            'pause_frequency': float(num_pauses / duration) if duration > 0 else 0
        }
        
    except ImportError:
        # Fallback if librosa not available
        return {
            'error': 'Audio analysis library not available',
            'duration_seconds': 0,
            'average_pitch_hz': 0,
            'pitch_variance': 0,
            'tempo_bpm': 0,
            'average_volume': 0,
            'num_pauses': 0,
            'pause_frequency': 0
        }
    except Exception as e:
        return {
            'error': f'Audio analysis failed: {str(e)}',
            'duration_seconds': 0
        }


def transcribe_audio(file_path: str, use_whisper_api: bool = False) -> str:
    """
    Transcribe audio file to text
    
    Args:
        file_path: Path to audio file
        use_whisper_api: Whether to use OpenAI Whisper API (requires API key)
    
    Returns:
        Transcribed text
    """
    if use_whisper_api:
        return transcribe_with_openai_api(file_path)
    else:
        return transcribe_with_local_whisper(file_path)


def transcribe_with_local_whisper(file_path: str) -> str:
    """Transcribe using local Whisper model"""
    try:
        import whisper
        
        model = whisper.load_model("base")  # or "small", "medium", "large"
        result = model.transcribe(file_path)
        return result['text']
        
    except ImportError:
        return "[Whisper not available - install openai-whisper]"
    except Exception as e:
        return f"[Transcription error: {str(e)}]"


def transcribe_with_openai_api(file_path: str) -> str:
    """Transcribe using OpenAI Whisper API"""
    try:
        import openai
        
        openai.api_key = os.getenv('OPENAI_API_KEY')
        
        with open(file_path, 'rb') as audio_file:
            transcript = openai.Audio.transcribe(
                model="whisper-1",
                file=audio_file
            )
        
        return transcript['text']
        
    except Exception as e:
        return f"[API transcription error: {str(e)}]"


def analyze_transcript(transcript: str) -> Dict:
    """
    Analyze transcript for interview performance metrics
    
    Args:
        transcript: Interview transcript text
    
    Returns:
        Dictionary with transcript analysis
    """
    # Word count and speaking rate
    words = transcript.split()
    word_count = len(words)
    
    # Filler words detection
    filler_words = ['um', 'uh', 'like', 'you know', 'actually', 'basically', 'literally']
    filler_count = sum(transcript.lower().count(filler) for filler in filler_words)
    
    # Sentence analysis
    sentences = [s.strip() for s in re.split(r'[.!?]+', transcript) if s.strip()]
    sentence_count = len(sentences)
    avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
    
    # Technical keywords detection
    technical_keywords = [
        'algorithm', 'data structure', 'complexity', 'optimize', 'scale',
        'performance', 'design', 'architecture', 'database', 'api',
        'system', 'distributed', 'microservice', 'cache', 'queue'
    ]
    
    found_keywords = []
    keyword_count = 0
    for keyword in technical_keywords:
        count = transcript.lower().count(keyword)
        if count > 0:
            keyword_count += count
            found_keywords.append(keyword)
    
    # STAR method detection
    star_indicators = {
        'situation': ['situation', 'context', 'background', 'scenario'],
        'task': ['task', 'challenge', 'problem', 'goal', 'objective'],
        'action': ['action', 'did', 'implemented', 'developed', 'created'],
        'result': ['result', 'outcome', 'achieved', 'improved', 'increased', 'reduced']
    }
    
    star_detected = {}
    for component, indicators in star_indicators.items():
        star_detected[component] = any(indicator in transcript.lower() for indicator in indicators)
    
    star_score = sum(star_detected.values()) / len(star_detected)
    
    # Metrics/numbers detection
    numbers_pattern = r'\d+[%]?|\d+x|\$\d+'
    metrics_found = len(re.findall(numbers_pattern, transcript))
    
    return {
        'word_count': word_count,
        'sentence_count': sentence_count,
        'avg_sentence_length': round(avg_sentence_length, 2),
        'filler_word_count': filler_count,
        'filler_percentage': round(filler_count / word_count * 100, 2) if word_count > 0 else 0,
        'technical_keyword_count': keyword_count,
        'technical_keywords_found': found_keywords,
        'star_method_detected': star_detected,
        'star_method_score': round(star_score, 2),
        'metrics_count': metrics_found,
        'has_metrics': metrics_found > 0
    }


def calculate_voice_score(audio_analysis: Dict, transcript_analysis: Dict) -> Dict:
    """
    Calculate overall voice performance score
    
    Args:
        audio_analysis: Audio analysis results
        transcript_analysis: Transcript analysis results
    
    Returns:
        Dictionary with overall score and breakdown
    """
    # Speaking rate score (120-150 WPM is ideal)
    duration_minutes = audio_analysis.get('duration_seconds', 0) / 60
    wpm = transcript_analysis.get('word_count', 0) / duration_minutes if duration_minutes > 0 else 0
    
    if 120 <= wpm <= 150:
        rate_score = 100
    elif wpm < 120:
        rate_score = max(0, 100 - (120 - wpm) * 2)
    else:
        rate_score = max(0, 100 - (wpm - 150) * 2)
    
    # Filler word score
    filler_percentage = transcript_analysis.get('filler_percentage', 0)
    filler_score = max(0, 100 - filler_percentage * 10)
    
    # Technical content score
    keyword_count = transcript_analysis.get('technical_keyword_count', 0)
    tech_score = min(100, keyword_count * 10)
    
    # STAR method score
    star_score = transcript_analysis.get('star_method_score', 0) * 100
    
    # Metrics/quantification score
    metrics_score = 100 if transcript_analysis.get('has_metrics', False) else 50
    
    # Overall score (weighted average)
    overall_score = (
        rate_score * 0.20 +
        filler_score * 0.25 +
        tech_score * 0.20 +
        star_score * 0.20 +
        metrics_score * 0.15
    )
    
    return {
        'overall_score': round(overall_score, 2),
        'words_per_minute': round(wpm, 2),
        'breakdown': {
            'speaking_rate': {
                'score': round(rate_score, 2),
                'wpm': round(wpm, 2),
                'ideal_range': '120-150 WPM'
            },
            'filler_words': {
                'score': round(filler_score, 2),
                'count': transcript_analysis.get('filler_word_count', 0),
                'percentage': transcript_analysis.get('filler_percentage', 0)
            },
            'technical_content': {
                'score': round(tech_score, 2),
                'keywords_found': transcript_analysis.get('technical_keywords_found', [])
            },
            'star_method': {
                'score': round(star_score, 2),
                'components': transcript_analysis.get('star_method_detected', {})
            },
            'quantification': {
                'score': round(metrics_score, 2),
                'metrics_count': transcript_analysis.get('metrics_count', 0)
            }
        }
    }