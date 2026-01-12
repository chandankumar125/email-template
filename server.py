import base64
import os
import shutil
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, UploadFile, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

import google.generativeai as genai

# Load environment variables
load_dotenv()

app = FastAPI()

# Directory Setup
BASE_DIR = Path(__file__).resolve().parent
PIC_DIR = BASE_DIR / "pic"
HTML_DIR = BASE_DIR / "html"
TEMPLATES_DIR = BASE_DIR / "templates"

# Ensure directories exist
PIC_DIR.mkdir(exist_ok=True)
HTML_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)

# Mount static files
app.mount("/pic", StaticFiles(directory=str(PIC_DIR)), name="pic")
app.mount("/html", StaticFiles(directory=str(HTML_DIR)), name="html")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

def intelligent_image_to_html(image_path: Path, api_key: str) -> str:
    """
    Uses Google Gemini 2.0 Flash to analyze the image and generate pixel-perfect HTML.
    """
    if not api_key:
        return "<!-- Error: No API Key provided. Please check your .env file for GOOGLE_API_KEY. -->"

    try:
        genai.configure(api_key=api_key)
        
        # Upload the file to Gemini
        sample_file = genai.upload_file(path=image_path, display_name="Figma Design")
        
        # Check for overriding logo
        logo_path = PIC_DIR / "logo.png"
        logo_instruction = ""
        if logo_path.exists():
            # Use a clean static path reference instead of messy base64
            logo_instruction = """
           - **LOGO OVERRIDE**: I have provided a specific logo file. YOU MUST USE THIS EXACT IMAGE TAG for the main logo:
             <img src="/pic/logo.png" alt="Logo" style="max-height: 48px; width: auto;" />
             Do NOT generate an SVG or text for the main logo. Use this <img> tag exactly.
                """

        # Set up the model
        model = genai.GenerativeModel(model_name="gemini-2.0-flash")
        
        prompt = f"""
        You are an elite Frontend Developer specializing in Pixel-Perfect implementations. 
        Your task is to replicate the attached interface design EXACTLY as a single HTML file.

         ### CRITICAL VISUAL REQUIREMENTS:
        1. **Text & Content**: 
           - Transcribe ALL text exactly as it appears. 
           {logo_instruction}
           - **LOGO RULE (Secondary)**: If no logic override is used, and the logo is text, write it as text.
           - Match font weights (regular, medium, bold) and sizes precisely.
        2. **Layout & Spacing**: 
           - Use your vision to estimate EXACT pixel values for padding, margins, and gaps. 
           - Maintain the visible hierarchy.
        3. **Dimensions & Scaling (IMPORTANT)**:
           - **WIDTH RULE**: The user wants a specific standard width. Set the main container `width: 471px` (or `max-width: 471px`). Center it horizontally.
           - **FULL WIDTH ELEMENTS**: If a button or section spans the full width of the card, set `width: 100%` or use `display: block`.
           - **PADDING**: Be generous with padding. If the design feels "airy", use `40px` or `60px` padding.
        4. **Colors & Gradients**: 
           - Extract EXTREMELY ACCURATE hex codes. 
           - Detect subtle background gradients (e.g., on buttons or cards) and implement them using `linear-gradient`.
        5. **Icons & Graphics (STRICT FIX)**:
           - **KNOWN ICONS**: If you see these icons, **USE THESE EXACT SVG PATHS** to avoid glitches (do not draw them yourself):
             - **User/Profile** (Person icon):
               `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>`
             - **Sparkle/Magic** (Purple icon): 
               `<svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" xmlns="http://www.w3.org/2000/svg"><path d="M12 2L14.5 9.5L22 12L14.5 14.5L12 22L9.5 14.5L2 12L9.5 9.5L12 2Z"/></svg>`
             - **Checkmark** (in buttons or lists):
               `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`
           - **COLOR RULE**:
             - The Sparkle icon MUST use the purple accent color (e.g., #8B5CF6).
             - Set `color: #8B5CF6` (or extracted purple) on the PARENT container and use `fill="currentColor"` or `stroke="currentColor"` on the SVG.
           - **FALLBACK STYLING**: Ensure icons have a background circle if shown in the design (e.g., dark circle behind the purple sparkle).
        6. **Feature/Insight Cards & Footers**:
           - **Feature Cards**: IF you see a distinct box with an icon on the left (like "AI Creative Insights"):
             - Use `display: flex; flex-direction: row; align-items: center; gap: 16px;`.
             - Ensure text is Left-Aligned.
             - Icon container: `width: 40px; height: 40px; display: flex; justify-content: center; align-items: center; background: rgba(255,255,255,0.1); border-radius: 8px; flex-shrink: 0;`
           - **Footer/Signatures**: IF you see a signature (e.g., "Best regards,"), ensure it is **Left-Aligned** or aligned according to the design (do not force center it).
        7. **Container**:
           - If the image shows a "card" floating on a background, implement the body background and the centered card container exactly.

         ### TECHNICAL RULES:
        - Output strictly **HTML** with **internal CSS** in `<style>` blocks.
        - **NO** Markdown formatting (no ```html fences).
        - **NO** external dependencies (no links to broken images or stylesheets).
        - Use modern CSS (Flexbox/Grid).
        - Use Google Fonts (Inter, Roboto, etc.) via `@import` to match the typography.
        
        Return ONLY the raw HTML code.
        """
        
        response = model.generate_content([sample_file, prompt])
        
        # Cleanup code block formatting if the model adds it
        cleaned_code = response.text.replace("```html", "").replace("```", "")
        
        return cleaned_code
        
    except Exception as e:
        print(f"Error generating code: {e}")
        print("Available models:")
        try:
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    print(f" - {m.name}")
        except:
            print("Could not list models.")
        return f"<!-- Error generating code: {str(e)} -->"

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.post("/convert")
async def convert_image(
    file: UploadFile = File(...)
):
    # 0. Get API Key from Environment
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key:
        return JSONResponse(status_code=500, content={
            "status": "error", 
            "message": "Server configuration error: GOOGLE_API_KEY not found in .env file."
        })

    # 1. Save the file
    file_location = PIC_DIR / file.filename
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # 2. Process the image using real AI
    generated_code = intelligent_image_to_html(file_location, api_key)
    
    # 3. Save the generated code
    html_filename = f"{Path(file.filename).stem}_converted.html"
    html_file_path = HTML_DIR / html_filename
    with open(html_file_path, "w", encoding="utf-8") as f:
        f.write(generated_code)
        
    import time
    # 4. Return result
    return JSONResponse(content={
        "status": "success",
        "code": generated_code,
        "preview_url": f"/html/{html_filename}?t={int(time.time())}",
        "original_image_url": f"/pic/{file.filename}?t={int(time.time())}"
    })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
