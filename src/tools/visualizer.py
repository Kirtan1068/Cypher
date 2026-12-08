import os
import logging
from google import genai
import webbrowser
from datetime import datetime

class Visualizer:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
            self.model_name = 'gemini-2.5-flash'
        else:
            logging.warning("Visualizer: No API Key found.")
            self.client = None

    async def generate(self, topic, viz_type):
        if not self.client:
            return "Visualizer Error: API Key missing."

        logging.info(f"Generating full HTML visualization: {topic} ({viz_type})")
        return await self._generate_full_html(topic, viz_type)

    def _clean_code(self, text):
        # Remove markdown code blocks if present
        clean = text.replace("```html", "").replace("```", "").strip()
        return clean

    async def _generate_full_html(self, topic, viz_type):
        # Unified prompt for both diagrams and animations
        # We ask for a complete, standalone HTML file.
        
        prompt = f"""
        Act as an expert Frontend Developer AND a Great Teacher.
        Create a SINGLE, COMPLETE, SELF-CONTAINED HTML file to visualize AND explain: "{topic}".
        Visualization Type: {viz_type} (Animation/Interactive or Diagram).

        **Goal**: Teach this concept to a student using a clear visual and a simple explanation.

        **Requirements:**
        1.  **Theme**: Dark Mode (Background: #1e1e1e, Text: #ffffff, Accents: #00ffcc).
        2.  **Structure**: 
            -   <h1>Title</h1>
            -   **Visual Container**:
                -   If Animation: Use a container `div` with `id="anim-container"` (Relative positioning).
                -   If Diagram: Use a `div` with class `mermaid`.
            -   **Explanation Section**: A styled div below the visual.
                -   Header: "<h3>How it Works</h3>".
                -   Use simple language.
        3.  **Visual Details**:
            -   **Labels**: Clear and readable.
            -   **Annotations**: Use arrows or text.
        4.  **Libraries**:
            -   If Diagram: Use <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>.
            -   If Animation: **DO NOT USE CANVAS**. Use HTML DOM Elements (`divs`) + CSS Transitions.
                -   Why? Canvas text blurs and overlaps. DOM elements handle text layout perfectly.
                -   Move elements using `style.transform = 'translate(...)'` or `style.left/top`.
        5.  **Logic**:
            -   Write ALL JavaScript inside <script> tags.
            -   Ensure no syntax errors.
        
        **Mermaid Specific Rules (CRITICAL):**
        -   **Quote ALL Labels**: `id["Label Text"]`.
        -   **NO Special Chars**: Do not use `()`, `{{}}`, `[]` INSIDE labels unless escaped. Keep labels simple.
        -   **NO Parentheses in Subgraph Names**: `subgraph "My Group"` (Good). `subgraph "My Group (A)"` (BAD).
        
        **Animation Specific Rules (CRITICAL):**
        -   Use `div` elements for nodes/actors. Style them with CSS (border-radius, background, box-shadow).
        -   Use `position: absolute` for moving parts within the container.
        -   Ensure text fits inside boxes (use padding/min-width).
        
        **Critical Rules:**
        -   Return ONLY the raw HTML code.
        
        **Critical Rules:**
        -   Return ONLY the raw HTML code.
        -   Do NOT include markdown backticks (```html).
        -   Do NOT include explanations outside the HTML.
        -   The file must run immediately when opened in a browser.
        """
        
        try:
            loop = asyncio.get_running_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(None, lambda: self.client.models.generate_content(model=self.model_name, contents=prompt)),
                timeout=30.0
            )
            html_content = self._clean_code(response.text)
            
            # Save to temp file
            output_dir = os.path.join(os.getcwd(), "visualizations")
            os.makedirs(output_dir, exist_ok=True)
            
            filename = f"viz_{int(datetime.now().timestamp())}.html"
            output_path = os.path.join(output_dir, filename)
            
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html_content)
                
            # Open - Force Browser
            try:
                import subprocess
                subprocess.Popen(["start", "chrome", output_path], shell=True)
            except:
                try:
                    subprocess.Popen(["start", "msedge", output_path], shell=True)
                except:
                    webbrowser.open(f"file://{output_path}")
                    
            return f"Visualization generated and opened: {filename}"
            
        except Exception as e:
            logging.error(f"Generation failed: {e}")
            return f"Failed to generate visualization: {e}"
