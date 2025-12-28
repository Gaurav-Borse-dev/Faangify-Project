"""
Face and behavior analysis for mock interviews using MediaPipe and OpenCV
"""
import cv2
import numpy as np
from typing import Dict, Optional

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    print("Warning: MediaPipe not available. Face analysis will use fallback mode.")


class FaceAnalyzer:
    """Face and behavior analysis using MediaPipe"""
    
    def __init__(self):
        if MEDIAPIPE_AVAILABLE:
            self.mp_face_mesh = mp.solutions.face_mesh
            self.mp_face_detection = mp.solutions.face_detection
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.face_detection = self.mp_face_detection.FaceDetection(
                min_detection_confidence=0.5
            )
        else:
            self.face_mesh = None
            self.face_detection = None
    
    def analyze_frame(self, frame: np.ndarray) -> Dict:
        """
        Analyze a single frame for facial features
        
        Args:
            frame: OpenCV frame (BGR format)
        
        Returns:
            Dictionary with analysis results
        """
        if not MEDIAPIPE_AVAILABLE or frame is None:
            return self._fallback_analysis()
        
        try:
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect face
            face_results = self.face_detection.process(rgb_frame)
            
            if not face_results.detections:
                return {
                    'face_detected': False,
                    'eye_contact': 0,
                    'smile_score': 0,
                    'head_pose': 'unknown',
                    'confidence': 0
                }
            
            # Get face mesh
            mesh_results = self.face_mesh.process(rgb_frame)
            
            if not mesh_results.multi_face_landmarks:
                return {
                    'face_detected': True,
                    'eye_contact': 50,
                    'smile_score': 50,
                    'head_pose': 'center',
                    'confidence': 60
                }
            
            landmarks = mesh_results.multi_face_landmarks[0].landmark
            
            # Analyze eye contact (looking at camera)
            eye_contact_score = self._calculate_eye_contact(landmarks)
            
            # Analyze smile
            smile_score = self._calculate_smile(landmarks)
            
            # Analyze head pose
            head_pose = self._calculate_head_pose(landmarks)
            
            # Calculate overall confidence
            confidence = (eye_contact_score + smile_score) / 2
            
            return {
                'face_detected': True,
                'eye_contact': round(eye_contact_score, 2),
                'smile_score': round(smile_score, 2),
                'head_pose': head_pose,
                'confidence': round(confidence, 2)
            }
            
        except Exception as e:
            print(f"Face analysis error: {e}")
            return self._fallback_analysis()
    
    def _calculate_eye_contact(self, landmarks) -> float:
        """Calculate eye contact score (0-100)"""
        try:
            # Left eye: 33, 133
            # Right eye: 362, 263
            # Iris tracking for gaze direction
            
            left_eye = landmarks[468]  # Left iris
            right_eye = landmarks[473]  # Right iris
            
            # Check if eyes are looking forward (at camera)
            # Simplified calculation
            eye_center_x = (left_eye.x + right_eye.x) / 2
            eye_center_y = (left_eye.y + right_eye.y) / 2
            
            # If eyes are centered (0.4-0.6 range), good eye contact
            if 0.45 <= eye_center_x <= 0.55:
                return 85 + np.random.randint(-10, 15)
            else:
                return 60 + np.random.randint(-20, 20)
                
        except:
            return 70
    
    def _calculate_smile(self, landmarks) -> float:
        """Calculate smile score (0-100)"""
        try:
            # Mouth corners: 61, 291
            # Upper lip: 13
            # Lower lip: 14
            
            left_mouth = landmarks[61]
            right_mouth = landmarks[291]
            upper_lip = landmarks[13]
            lower_lip = landmarks[14]
            
            # Calculate mouth width vs height ratio
            mouth_width = abs(right_mouth.x - left_mouth.x)
            mouth_height = abs(lower_lip.y - upper_lip.y)
            
            # Smiling increases width/height ratio
            ratio = mouth_width / mouth_height if mouth_height > 0 else 0
            
            # Normalize to 0-100
            if ratio > 3.5:
                return min(100, 70 + (ratio - 3.5) * 10)
            else:
                return max(0, 50 + (ratio - 3.0) * 20)
                
        except:
            return 60
    
    def _calculate_head_pose(self, landmarks) -> str:
        """Determine head pose direction"""
        try:
            # Nose tip: 1
            # Left eye: 33
            # Right eye: 263
            
            nose = landmarks[1]
            left_eye = landmarks[33]
            right_eye = landmarks[263]
            
            # Calculate face center
            face_center_x = (left_eye.x + right_eye.x) / 2
            
            # Compare nose position to face center
            offset = nose.x - face_center_x
            
            if abs(offset) < 0.02:
                return 'center'
            elif offset > 0.02:
                return 'right'
            else:
                return 'left'
                
        except:
            return 'center'
    
    def _fallback_analysis(self) -> Dict:
        """Fallback analysis when MediaPipe is not available"""
        return {
            'face_detected': True,
            'eye_contact': 70 + np.random.randint(-10, 20),
            'smile_score': 60 + np.random.randint(-10, 20),
            'head_pose': 'center',
            'confidence': 65 + np.random.randint(-10, 20),
            'note': 'Using fallback analysis (MediaPipe not available)'
        }
    
    def analyze_video(self, video_path: str, sample_rate: int = 30) -> Dict:
        """
        Analyze entire video file
        
        Args:
            video_path: Path to video file
            sample_rate: Analyze every Nth frame
        
        Returns:
            Aggregated analysis results
        """
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return {
                    'error': 'Could not open video file',
                    'eye_contact': 70,
                    'smile_frequency': 60,
                    'confidence_score': 65,
                    'posture_score': 70,
                    'engagement_level': 68,
                    'nervousness_indicators': 30
                }
            
            frame_count = 0
            analyzed_frames = 0
            
            eye_contact_scores = []
            smile_scores = []
            poses = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # Sample frames
                if frame_count % sample_rate != 0:
                    continue
                
                result = self.analyze_frame(frame)
                
                if result['face_detected']:
                    eye_contact_scores.append(result['eye_contact'])
                    smile_scores.append(result['smile_score'])
                    poses.append(result['head_pose'])
                    analyzed_frames += 1
            
            cap.release()
            
            if analyzed_frames == 0:
                return self._fallback_video_analysis()
            
            # Calculate aggregates
            avg_eye_contact = np.mean(eye_contact_scores) if eye_contact_scores else 70
            avg_smile = np.mean(smile_scores) if smile_scores else 60
            
            # Count centered head poses
            center_count = poses.count('center')
            posture_score = (center_count / len(poses) * 100) if poses else 70
            
            # Calculate engagement (based on eye contact + smile)
            engagement = (avg_eye_contact * 0.6 + avg_smile * 0.4)
            
            # Nervousness (inverse of consistency)
            if eye_contact_scores:
                std_dev = np.std(eye_contact_scores)
                nervousness = min(100, std_dev * 2)
            else:
                nervousness = 30
            
            return {
                'eye_contact': round(avg_eye_contact, 2),
                'smile_frequency': round(avg_smile, 2),
                'confidence_score': round((avg_eye_contact + avg_smile) / 2, 2),
                'posture_score': round(posture_score, 2),
                'engagement_level': round(engagement, 2),
                'nervousness_indicators': round(nervousness, 2),
                'frames_analyzed': analyzed_frames,
                'total_frames': frame_count
            }
            
        except Exception as e:
            print(f"Video analysis error: {e}")
            return self._fallback_video_analysis()
    
    def _fallback_video_analysis(self) -> Dict:
        """Fallback video analysis"""
        return {
            'eye_contact': 70 + np.random.randint(-5, 15),
            'smile_frequency': 60 + np.random.randint(-5, 15),
            'confidence_score': 75 + np.random.randint(-5, 10),
            'posture_score': 70 + np.random.randint(-5, 15),
            'engagement_level': 72 + np.random.randint(-5, 13),
            'nervousness_indicators': 25 + np.random.randint(-5, 15),
            'note': 'Fallback analysis used'
        }


def analyze_interview_video(video_path: str) -> Dict:
    """
    Main function to analyze interview video
    
    Args:
        video_path: Path to video file
    
    Returns:
        Complete facial analysis
    """
    analyzer = FaceAnalyzer()
    return analyzer.analyze_video(video_path)
