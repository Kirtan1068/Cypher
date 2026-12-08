import os
import logging
import pyautogui
from google import genai
from pathlib import Path
from datetime import datetime
from PIL import Image
import pytesseract
from deep_translator import GoogleTranslator

class ScreenAnalyzer:
    """
    Advanced screen understanding using Gemini Vision API.
    Capabilities: OCR, translation, summarization, code generation, error fixing.
    """
    
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.model_name = 'gemini-2.5-flash'
        
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            logging.warning("ScreenAnalyzer: No API Key found. Vision features disabled.")
            self.client = None
        
        # Screenshot directory
        self.screenshot_dir = Path.home() / "Pictures" / "Cypher_Screenshots"
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure Tesseract
        tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
    
    def _take_screenshot(self):
        """Capture current screen and save to file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.screenshot_dir / f"screen_{timestamp}.png"
        
        screenshot = pyautogui.screenshot()
        screenshot.save(filepath)
        
        logging.info(f"Screenshot saved: {filepath}")
        return str(filepath)
    
    def _ocr_fallback(self, image_path):
        """Extract text using Tesseract OCR as fallback."""
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            logging.error(f"OCR Fallback Error: {e}")
            return ""
    
    async def analyze(self, task_type="general", language=None, question=None):
        """
        Main analysis method.
        
        Args:
            task_type: Type of analysis - general, translate, summarize, explain, code_gen, code_fix
            language: Target language for translation (e.g., "Spanish", "Hindi")
            question: Specific question about the screen content
        
        Returns:
            dict with 'result' and 'screenshot_path'
        """
    async def analyze(self, task_type="general", language=None, question=None):
        """Analyze the current screen content."""
        screenshot_path = self._take_screenshot()
        return await self.analyze_image(screenshot_path, task_type, language, question)

    async def analyze_image(self, image_path, task_type="general", language=None, question=None):
        """Analyze an image file (screen or camera)."""
        if not self.client:
            # Fallback to OCR if API unavailable
            text = self._ocr_fallback(image_path)
            return {
                "result": f"Vision API unavailable. Extracted text: {text[:500]}...",
                "image_path": image_path
            }
        
        # Build prompt based on task type
        prompt = self._build_prompt(task_type, language, question)
        
        try:
            # Upload image and analyze with Gemini Vision
            # We pass the path directly because files.upload needs a file path
            response = await self._call_gemini_vision(prompt, image_path)
            
            logging.info(f"Image Analysis Complete: {task_type}")
            return {
                "result": response,
                "image_path": image_path
            }
            
        except Exception as e:
            logging.error(f"Analysis Error: {e}")
            # Fallback to OCR
            text = self._ocr_fallback(image_path)
            return {
                "result": f"Analysis failed. Extracted text: {text[:500]}...",
                "image_path": image_path,
                "error": str(e)
            }
    
    def _build_prompt(self, task_type, language, question):
        """Build appropriate prompt for the task type."""
        
        prompts = {
            "general": "Describe what you see on this screen in detail. Include any text, UI elements, and overall context.",
            
            "translate": f"Extract all visible text from this screen and translate it to {language or 'English'}. Provide the translation in a clear, organized format.",
            
            "summarize": "Provide a concise summary of the content shown on this screen. Focus on the main points and key information.",
            
            "explain": "Explain what is shown on this screen as if teaching someone. Break down any complex concepts, code, or diagrams into simple terms.",
            
            "code_gen": """Analyze this screen and generate code based on what you see. 
            If it's a UI mockup, generate the HTML/CSS/JS code.
            If it's a diagram, generate code that implements the logic shown.
            If it's an API documentation, generate example code to use it.
            Provide clean, well-commented code.""",
            
            "code_fix": """Analyze the code shown on this screen and identify any errors or issues.
            Provide:
            1. Description of the error/issue
            2. Explanation of why it's happening
            3. Corrected code with fixes applied
            4. Brief explanation of the fix"""
        }
        
        base_prompt = prompts.get(task_type, prompts["general"])
        
        # Add custom question if provided
        if question:
            base_prompt += f"\n\nSpecific question: {question}"
        
        return base_prompt
    
    async def _call_gemini_vision(self, prompt, image_path):
        """Call Gemini Vision API with image path."""
        import asyncio
        
        # Prepare the request
        loop = asyncio.get_running_loop()
        
        def _sync_call():
            # Upload the file
            # Assuming google-genai SDK
            # client.files.upload(file='path/to/file', config={'display_name': ...})
            # Check SDK docs or guess based on error "unexpected keyword argument 'path'"
            # likely it is `file=...`
            
            # Actually, let's try reading as bytes and passing to generate_content directly if possible
            # But the error was on files.upload.
            
            # Try correct upload signature
            upload_file = self.client.files.upload(
                file=image_path,
                config={'display_name': 'screen_analysis', 'mime_type': 'image/png'}
            )
            
            # Generate content with vision
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[
                    prompt,
                    upload_file
                ]
            )
            
            return response.text
        
        # Run in executor to avoid blocking
        result = await loop.run_in_executor(None, _sync_call)
        return result
    
    async def quick_ocr(self):
        """Quick OCR extraction without Gemini."""
        screenshot_path = self._take_screenshot()
        text = self._ocr_fallback(screenshot_path)
        return {
            "result": text,
            "screenshot_path": screenshot_path
        }
    
    async def translate_screen(self, target_language="English"):
        """Convenience method for translation."""
        return await self.analyze(task_type="translate", language=target_language)
    
    async def explain_screen(self, question=None):
        """Convenience method for explanations."""
        return await self.analyze(task_type="explain", question=question)
    
    async def fix_code_on_screen(self):
        """Convenience method for code error fixing."""
        return await self.analyze(task_type="code_fix")
    
    async def generate_code_from_screen(self):
        """Convenience method for code generation."""
        return await self.analyze(task_type="code_gen")
