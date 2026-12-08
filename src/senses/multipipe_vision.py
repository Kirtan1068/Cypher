import cv2
import threading
import time
import logging
import numpy as np
from pathlib import Path

try:
    import mediapipe as mp
    MP_AVAILABLE = True
except ImportError:
    MP_AVAILABLE = False
    mp = None

class MultiPipeVision:
    """
    Advanced Vision System using MediaPipe.
    Capabilities:
    - Face Detection (Fast & Robust)
    - Face Mesh (Landmarks for expression/attention)
    - Hand Tracking (Optional gesture control)
    - Face Recognition (using dlib/face_recognition or fallback to OpenCV LBPH)
    """
    
    def __init__(self, callback=None, camera_index=0):
        self.callback = callback
        self.camera_index = camera_index
        self.running = False
        self.thread = None
        
        # Paths
        self.data_dir = Path.home() / ".cypher" / "vision"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        if not MP_AVAILABLE:
            logging.error("MediaPipe not available. Vision disabled.")
            return

        try:
            # MediaPipe Solutions
            # Check for solutions attribute (might happen if partial install)
            if not hasattr(mp, 'solutions'):
                 logging.error("MediaPipe installed but missing 'solutions'. Warning: Vision disabled.")
                 self.mp_available = False
                 return
                 
            self.mp_available = True
            self.mp_face_detection = mp.solutions.face_detection
            self.mp_face_mesh = mp.solutions.face_mesh
            self.mp_hands = mp.solutions.hands
            self.mp_drawing = mp.solutions.drawing_utils
            self.mp_drawing_styles = mp.solutions.drawing_styles
            
            # Detectors
            self.face_detection = self.mp_face_detection.FaceDetection(model_selection=0, min_detection_confidence=0.5)
            # Face Mesh (Optional - heavy)
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
        except Exception as e:
            logging.error(f"Failed to initialize MediaPipe components: {e}")
            self.mp_available = False
        
        # State
        self.current_frame = None
        self.last_seen_face_time = 0
        self.is_looking_at_camera = False
        
        # Recognition (Simple LBPH fallback for now, as face_recognition lib is heavy/dlib dependent)
        # We'll use OpenCV's built-in recognizer if we want to identify *who* it is,
        # but for now, we focus on *presence* and *attention*.
        pass

    def start(self):
        if self.running: return
        if not getattr(self, 'mp_available', False):
             logging.warning("Cannot start Vision: MediaPipe unavailable.")
             return
             
        self.running = True
        self.thread = threading.Thread(target=self._vision_loop, daemon=True)
        self.thread.start()
        logging.info("MultiPipe Vision System Started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        logging.info("Vision System Stopped.")
        
    def get_latest_frame(self, save_path=None):
        if self.current_frame is None: return None
        try:
             # Annotate frame before saving? Or raw?
             # Let's save the raw frame for analysis, but maybe return annotated for UI if needed.
             # For now, save raw.
             frame = self.current_frame.copy()
             if save_path:
                 cv2.imwrite(save_path, frame)
                 return save_path
        except Exception as e:
            logging.error(f"Frame Save Failed: {e}")
        return None

    def _vision_loop(self):
        cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        if not cap.isOpened():
             logging.error("Vision: Could not open camera.")
             self.running = False
             return
             
        while self.running:
            success, image = cap.read()
            if not success:
                time.sleep(0.1)
                continue
                
            # Cache raw frame
            self.current_frame = image.copy()
            
            # MediaPipe processing
            # Convert BGR to RGB
            image.flags.writeable = False
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # 1. Face Detection (Fastest)
            results = self.face_detection.process(image_rgb)
            
            if results.detections:
                for detection in results.detections:
                    # Bounding Box
                    # bboxC = detection.location_data.relative_bounding_box
                    # h, w, c = image.shape
                    # bbox = (int(bboxC.xmin * w), int(bboxC.ymin * h), int(bboxC.width * w), int(bboxC.height * h))
                    
                    # Report sighting
                    self._report_face_detected()
                    
                    # Check for attention (simplified)
                    # If face keypoints (nose, eyes) are centered
                    # detection.location_data.relative_keypoints[2] # Nose tip
                    nose = detection.location_data.relative_keypoints[2]
                    if 0.3 < nose.x < 0.7 and 0.3 < nose.y < 0.7:
                        self.is_looking_at_camera = True
                    else:
                        self.is_looking_at_camera = False
            else:
                self.is_looking_at_camera = False
            
            # 2. Face Mesh (Optional - for advanced expressions like blink/smile)
            # mesh_results = self.face_mesh.process(image_rgb)
            # if mesh_results.multi_face_landmarks:
            #     pass 
            
            time.sleep(0.05) # ~20 FPS limit
            
        cap.release()
        
    def _report_face_detected(self):
        now = time.time()
        if now - self.last_seen_face_time > 5.0:
            logging.info("Vision: User detected.")
            if self.callback:
                self.callback("saw_face:User")
            self.last_seen_face_time = now
