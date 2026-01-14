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
        Task:
        Convert the provided Figma email design into production-ready HTML email code that visually matches the original design as close as possible (95–100%).

        Critical Requirements (Must Follow):

        1. Email-Safe Layout (MANDATORY)
        - Use table-based layout only (<table><tr><td>).
        - Do NOT use: div, flexbox, grid, position, float, or margin.
        - All spacing must be done using table cells and padding.

        2. Styling Rules
        - Use inline CSS only (no <style> blocks, no external CSS).
        - Explicitly define:
          - font-size
          - line-height
          - font-weight
          - letter-spacing (if used)
        - Font fallback must be:
          `font-family: -apple-system, BlinkMacSystemFont, Arial, Helvetica, sans-serif;`

        3. Container & Card Design
        - Center the email horizontally.
        - Fixed width container (**360px**).
        - Dark background (#000000) for body.
        - Inner card with:
          - Background: #0E0E11
          - Rounded corners: border-radius: 24px
          - Soft section separation using spacing (not shadows).
        - ✅ Gradients are allowed if they can be made Outlook-safe (use VML for Outlook where needed).
        - ✅ Soft shadows/glows are allowed if subtle and degrade gracefully in Outlook/Gmail (prefer VML/solid fallbacks).

        4. Header Section
        - {logo_instruction}
        - Place the Vibelets logo image at the top, centered.
        - **GLASS EFFECT**: Simulate a glass header.
          - Background: Semi-transparent dark (e.g., `rgba(255, 255, 255, 0.03)` or `#1A1A1A`).
          - **STROKE/BORDER**: Add a subtle bottom border: `border-bottom: 1px solid rgba(255, 255, 255, 0.1);`.
        - Maintain original spacing above and below the logo.
        - Main headline:
          - Larger font size
          - Bold
          - Center aligned
        - Sub-headline slightly muted and smaller.

        5. Typography & Spacing (VERY IMPORTANT)
        - Match the visual hierarchy of the original design:
          - Headings: bold, larger
          - Body text: lighter color, relaxed line height
        - Paragraph spacing must visually match the original Figma spacing.
        - Use consistent vertical rhythm throughout the email.

        6. Secure Integration Box
        - Create a subtle rounded rectangle section.
        - Use lighter dark background for contrast.
        - Include:
          - Lock/secure icon (image or Unicode-safe fallback)
          - Two lines of helper text
        - Rounded corners required.

        7. CTA Button (CRITICAL)
        - Button must be bulletproof for email clients:
        - Built using a nested table
        - <a> tag inside <td>
        - Pill-shaped (border-radius: 24px)
        - Background can be a purple gradient (as per design). Use VML gradient for Outlook.
        - Center aligned
        - Text must be vertically centered
        - Must work in Gmail, Outlook, Apple Mail

        8. VIP Benefits Section
        - Section title with icon aligned to text.
        - Each benefit row must:
          - Use table rows
          - Icon in left column
          - Text in right column
          - Consistent spacing between rows.

        9. Bonus & Help Section
        - Clearly separated using spacing.
        - Secondary CTA button with calendar icon.
        - Maintain same button style as primary CTA.

        10. Footer
        10. **Footer (Socials)**:
        - **GLASS EFFECT**: Simulate a glass footer.
          - Background: Semi-transparent dark (e.g., `rgba(255, 255, 255, 0.03)`).
          - **STROKE/BORDER**: Add a subtle top border: `border-top: 1px solid rgba(255, 255, 255, 0.1);`.
        - **MANDATORY**: Use the specific social icon images provided below.
        - **Alignment**: Centered row.
        - **Spacing**: 12px gap between icons.

        ### REQUIRED ASSETS (Use these Image Tags):
        - **Sparkle/Vector Icon**: `<img src="/pic/Vector.png" width="24" height="24" style="display:inline-block; border:0; vertical-align:middle;" alt="Sparkle" />`
        - **Instagram**: `<img src="/pic/insta.png" width="32" height="32" style="display:inline-block; border:0;" alt="Instagram" />`
        - **LinkedIn**: `<img src="/pic/linkedin.png" width="32" height="32" style="display:inline-block; border:0;" alt="LinkedIn" />`
        - **Skool**: `<img src="/pic/skool.png" width="32" height="32" style="display:inline-block; border:0;" alt="Skool" />`
        - **X (Twitter)**: `<img src="/pic/twitter.png" width="32" height="32" style="display:inline-block; border:0;" alt="X" />`
        
        - **Other Icons (Use SVGs)**:
        - **Checkmark**: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#6366F1" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>`
        - **Lock**: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#6B7280" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>`
        - **Gift**: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2"><polyline points="20 12 20 22 4 22 4 12"></polyline><rect x="2" y="7" width="20" height="5"></rect><line x1="12" y1="22" x2="12" y2="7"></line><path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z"></path><path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"></path></svg>`
        - **Calendar**: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>`
        - **ArrowRight**: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>`

        ### COMPATIBILITY NOTE:
        - For the purpose of this exact visual match, use these inline SVGs.
        - Ensure they are vertically aligned middle (`vertical-align: middle`).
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
