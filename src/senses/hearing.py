import speech_recognition as sr
import logging
import threading

class STT:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        # self.microphone is removed to avoid Thread contention
        self.running = False
        self.current_lang = "en-IN"

    def load_model(self, lang_code):
        # Map ISO codes to Google Speech Recognition codes
        lang_map = {
            # --- Indian ---
            "en": "en-US",
            "hi": "hi-IN",
            "bn": "bn-IN",
            "ta": "ta-IN",
            "te": "te-IN",
            "mr": "mr-IN",
            "gu": "gu-IN",
            "kn": "kn-IN",
            "ml": "ml-IN",
            "ur": "ur-IN",
            "pa": "pa-IN",
            
            # --- Foreign ---
            "es": "es-ES",
            "fr": "fr-FR",
            "de": "de-DE",
            "ja": "ja-JP",
            "zh": "cmn-Hans-CN",
            "ru": "ru-RU",
            "ar": "ar-SA",
            "it": "it-IT",
            "pt": "pt-BR",
            "ko": "ko-KR"
        }
        self.current_lang = lang_map.get(lang_code, "en-US")
        logging.info(f"STT Language set to: {self.current_lang}")
        return True

    def listen_loop(self, callback):
        self.running = True
        logging.info("STT Listening (Google Web Speech)...")
        
        # Instantiate LOCALLY to avoid context manager conflicts across threads
        mic = sr.Microphone()
        
        try:
            with mic as source:
                # ENABLE ambient noise calibration for better accuracy
                logging.info("Calibrating for ambient noise... (1 second)")
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
                
                # Lower threshold for better sensitivity
                self.recognizer.energy_threshold = max(200, self.recognizer.energy_threshold)
                self.recognizer.dynamic_energy_threshold = True # Adapt to environment
                self.recognizer.pause_threshold = 0.8 # Standard pause
                
                logging.info(f"Microphone Ready: Threshold={self.recognizer.energy_threshold}")
                
                while self.running:
                    try:
                        # Increased timeout and phrase limit for better capture
                        logging.debug("Listening for speech...")
                        audio = self.recognizer.listen(source, timeout=3.0, phrase_time_limit=20)
                        
                        # Recognize with alternatives for better accuracy
                        try:
                            # Get multiple alternatives
                            result = self.recognizer.recognize_google(
                                audio, 
                                language=self.current_lang,
                                show_all=True
                            )
                            
                            if result:
                                # show_all returns dict with 'alternative' key
                                if isinstance(result, dict) and 'alternative' in result:
                                    alternatives = result['alternative']
                                    if alternatives:
                                        # Pick best (first is highest confidence)
                                        text = alternatives[0].get('transcript', '')
                                        confidence = alternatives[0].get('confidence', 0.0)
                                        
                                        logging.info(f"Recognized: '{text}' (confidence: {confidence:.2f})")
                                        
                                        # Log alternatives for debugging
                                        if len(alternatives) > 1:
                                            alts = [a.get('transcript') for a in alternatives[1:3]]
                                            logging.debug(f"Alternatives: {alts}")
                                        
                                        if text:
                                            callback(text)
                                else:
                                    # Fallback if show_all didn't work
                                    text = str(result)
                                    if text:
                                        logging.info(f"Recognized (fallback): '{text}'")
                                        callback(text)
                                        
                        except sr.UnknownValueError:
                            logging.debug("No speech detected")
                        except sr.RequestError as e:
                            logging.error(f"STT API Error: {e}")
                            
                    except sr.WaitTimeoutError:
                        pass # Loop and check self.running
                    except Exception as e:
                        logging.error(f"STT Loop Error: {e}")
                        # Optional: break if critical, or continue
                        
        except OSError as e:
            logging.error(f"Microphone init failed: {e}")
        except Exception as e:
            logging.error(f"Critical STT Crash: {e}")


    def stop(self):
        self.running = False
