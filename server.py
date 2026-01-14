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
             # Use a clean static path reference if available
            logo_instruction = """
           - **LOGO CHECK**: A generic logo file is available at `/pic/logo.png`.
             Check if this file visually matches the header in the design.
             - **IF YES (Match)**: Use `<img src="/pic/logo.png" style="max-height: 48px; width: auto;" />`.
             - **IF NO (Mismatch)**: IGNORE the file and replicate the header logo using HTML text or SVG (e.g. "V // VIBELETS" gradient text).
                """

        # Set up the model
        model = genai.GenerativeModel(model_name="gemini-2.0-flash")
        
        prompt = f"""
        Task: Convert the provided Figma design into a pixel-perfect, production-ready HTML email.

        Requirements (Must Follow Exactly):

        1. Email Compatibility
        - Use table-based layout only (no CSS Grid, no Flexbox for structure).
        - Must render correctly in Gmail, Outlook (Windows & Mac), Apple Mail, Yahoo, iOS, Android.
        - Include:
          - basic email CSS reset
          - Outlook (mso) fixes
          - inline-safe CSS and fallback fonts

        2. Layout & Structure
        - Overall wrapper with white background.
        - Centered email container:
          - max-width: 600px
          - background color: #050505
          - rounded corners: 20px
        - Use separate sections for:
          - Header (top glassmorphism card)
          - Main content
          - Secure info box
          - Primary CTA
          - VIP benefits list
          - Bonus section
          - Secondary CTA
          - Footer (bottom glassmorphism card)

        3. Styling Rules
        - Font stack:
          'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif
        - Headings:
          - H1: 24px, font-weight 600, white, centered
        - Body text:
          - 16px, color #9CA0A8, line-height 1.6
        - Subtitle:
          - 18px, color #9CA0A8, centered

        4. Glassmorphism Cards
        - Header top & footer bottom cards must include:
          - backdrop-filter: blur(100px)
          - inset white shadow: rgba(255,255,255,0.12)
          - rounded corners (20px)
          - inner padding: 20px
        - Important: Provide solid-color fallbacks and Outlook-safe structure (Outlook will not support backdrop-filter).

        5. Buttons (CTA)
        - Full-width button (max-width 250px), centered
        - Gradient background:
          linear-gradient(90deg, #645EBA 0%, #645EBA 100%)
        - Height via padding (14px 24px)
        - Border radius: 30px
        - Include inline SVG arrow icon
        - Must be bulletproof:
          - use nested table
          - Outlook VML fallback for gradient + radius

        6. Icons & Images
        - All images must use:
          style="max-height: XXpx; width:auto; vertical-align:middle;"
        - Icons included:
          - Logo (48px height)
          - Secure icon
          - VIP icon
          - Check icons for bullet points
          - Social icons in footer
        - {logo_instruction}
        - Use these local preview paths for images:
          - Logo: /pic/logo.png

        7. Secure Box
        - Rounded container with blur background
        - Includes:
          - Lock icon
          - “Secure integration. Disconnect anytime.”
          - Disclaimer text in italic

        8. Personalization
        - Include dynamic placeholder:
          Hi [First Name],

        9. Responsive Behavior
        - Add a media query for screens ≤ 600px:
          - container becomes full width
          - border radius removed
          - button becomes 100% width
          - font sizes slightly reduced
        - You may use a single <style> block ONLY for the reset + responsive media query; all other styling must be inline.

        10. Footer
        - Founder sign-off
        - Social icons row
        - Support email link
        - Terms & Privacy links
        - Copyright text

        11. Code Quality
        - Clean indentation
        - No unused CSS
        - No external CSS files
        - SVGs inline
        - Images referenced via relative/preview paths (e.g. /pic/logo.png). In real email sending, replace with absolute URLs.

        REQUIRED ASSETS (Use these Image Tags):
        - Sparkle/Vector Icon: <img src="/pic/Vector.png" width="24" height="24" style="display:inline-block; border:0; vertical-align:middle;" alt="Sparkle" />
        - Instagram: <img src="/pic/insta.png" width="32" height="32" style="display:inline-block; border:0;" alt="Instagram" />
        - LinkedIn: <img src="/pic/linkedin.png" width="32" height="32" style="display:inline-block; border:0;" alt="LinkedIn" />
        - Skool: <img src="/pic/skool.png" width="32" height="32" style="display:inline-block; border:0;" alt="Skool" />
        - X (Twitter): <img src="/pic/twitter.png" width="32" height="32" style="display:inline-block; border:0;" alt="X" />

        Output:
        - Return only the final HTML email code, starting from <!DOCTYPE html> and ending with </html>.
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
