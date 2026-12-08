import cv2
import threading
import time
import logging
import os
import numpy as np
from pathlib import Path

class VisionSystem:
    def __init__(self, callback=None, camera_index=0):
        self.callback = callback
        self.camera_index = camera_index
        self.running = False
        self.thread = None
        
        # Paths
        self.data_dir = Path.home() / ".cypher" / "vision"
        self.faces_dir = self.data_dir / "faces"
        self.model_path = self.data_dir / "face_model.yml"
        
        self.faces_dir.mkdir(parents=True, exist_ok=True)
        
        # OpenCV Face Detection (Haar Cascade - Built-in, No Extra Deps)
        # Use default path or load from cv2.data (more reliable)
        try:
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        except Exception as e:
            logging.error(f"Vision: Failed to load Haar Cascade: {e}")
            self.face_cascade = None
        
        # OpenCV Face Recognizer (LBPH)
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.is_trained = False
        self._load_model()
        
        # State
        self.last_seen = {} # {name: timestamp}
        self.learning_mode = False
        self.learning_name = None
        self.learning_samples = []

    def _load_model(self):
        if self.model_path.exists():
            try:
                self.recognizer.read(str(self.model_path))
                self.is_trained = True
                logging.info("Vision: Face Model Loaded.")
            except Exception as e:
                logging.error(f"Vision: Failed to load model: {e}")

    def start(self):
        if self.running: return
        # Check cascade
        if self.face_cascade is None or self.face_cascade.empty():
            logging.error("Vision Start Failed: Haar Cascade not loaded.")
            return

        self.running = True
        self.thread = threading.Thread(target=self._vision_loop, daemon=True)
        self.thread.start()
        logging.info("Vision System Started.")

    def get_latest_frame(self, save_path=None):
        """Capture and return the current frame as a file path"""
        if not self.running: return None
        
        # We need to grab a frame from the loop or trigger a one-off?
        # Since _vision_loop consumes the feed, we should cache the 'last_frame' in self
        if hasattr(self, 'current_frame') and self.current_frame is not None:
             try:
                 if save_path:
                     cv2.imwrite(save_path, self.current_frame)
                     return save_path
             except Exception as e:
                 logging.error(f"Frame Save Failed: {e}")
                 return None
        return None

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)

    def learn_face(self, name):
        """Start learning a new face"""
        self.learning_name = name
        self.learning_samples = []
        self.learning_mode = True
        return f"Look at the camera. Learning face: {name}..."

    def _vision_loop(self):
        cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW) # DSHOW for faster start on Windows
        if not cap.isOpened():
            logging.error("Vision: Could not open camera.")
            self.running = False
            return

        while self.running:
            success, image = cap.read()
            if not success:
                time.sleep(1.0)
                continue
            
            # Cache for external access
            self.current_frame = image.copy()
            
            # Grayscale for Detection & Recognition
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect Faces
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )
            
            for (x, y, w, h) in faces:
                try:
                    # Crop Face
                    gray_roi = gray[y:y+h, x:x+w]
                    
                    # Learning Mode
                    if self.learning_mode and self.learning_name:
                         self._handle_learning(gray_roi)
                    
                    # Recognition Mode
                    elif self.is_trained:
                        id_, conf = self.recognizer.predict(gray_roi)
                        # LBPH: Lower confidence is better (0 = perfect)
                        if conf < 70: 
                            name = self._get_name_by_id(id_)
                            self._report_sighting(name, conf)
                        else:
                            pass # Unknown
                            
                except Exception:
                    pass
            
            time.sleep(0.05) # ~20 FPS
            
        cap.release()

    def _handle_learning(self, gray_roi):
        self.learning_samples.append(gray_roi)
        logging.info(f"Captured sample {len(self.learning_samples)}/50 for {self.learning_name}")
        
        if len(self.learning_samples) >= 50:
            self.learning_mode = False
            self._train_model()
            if self.callback:
                self.callback(f"Successfully learned face: {self.learning_name}")
            self.learning_name = None

    def _train_model(self):
        """Train classifier with all data in data_dir"""
        logging.info("Training Face Model...")
        faces = []
        ids = []
        
        # 1. Save new samples first
        if self.learning_name and self.learning_samples:
             person_dir = self.faces_dir / self.learning_name
             person_dir.mkdir(exist_ok=True)
             for i, sample in enumerate(self.learning_samples):
                 cv2.imwrite(str(person_dir / f"{i}.jpg"), sample)
        
        # 2. Load ALL data
        label_map = {}
        current_id = 0
        
        for person_path in self.faces_dir.iterdir():
            if person_path.is_dir():
                label_map[current_id] = person_path.name
                for img_path in person_path.glob("*.jpg"):
                    img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
                    if img is not None:
                        faces.append(img)
                        ids.append(current_id)
                current_id += 1
                
        if faces:
            self.recognizer.train(faces, np.array(ids))
            self.recognizer.write(str(self.model_path))
            self.is_trained = True
            
            # Save Label Map
            with open(self.data_dir / "labels.csv", "w") as f:
                for id_, name in label_map.items():
                    f.write(f"{id_},{name}\n")
            
            logging.info("Training Complete.")
        else:
             logging.warning("No face data to train.")

    def _get_name_by_id(self, id_):
        try:
             with open(self.data_dir / "labels.csv", "r") as f:
                 for line in f:
                     parts = line.strip().split(",")
                     if int(parts[0]) == id_:
                         return parts[1]
        except:
             return "Unknown"
        return "Unknown"

    def _report_sighting(self, name, conf):
        now = time.time()
        last = self.last_seen.get(name, 0)
        
        if now - last > 10:
            logging.info(f"Saw {name} (Conf: {conf})")
            if self.callback:
                self.callback(f"saw_face:{name}")
            self.last_seen[name] = now
