import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from pydantic import BaseModel
from typing import Optional

from converter.text_extractor import extract_text_from_file
from converter.header_cleaner import clean_and_extract_metadata
from converter.chapter_parser import parse_chapters
from converter.cover_generator import generate_cover
from converter.multi_exporter import Exporter

app = FastAPI(title="Novel2Epub")

# Setup directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(BASE_DIR, "temp")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
WEB_DIR = os.path.join(BASE_DIR, "web")
os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=os.path.join(WEB_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(WEB_DIR, "templates"))

# Store temporary state (in-memory for demo, should be DB in prod)
conversion_sessions = {}

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={"request": request})

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    session_id = str(uuid.uuid4())
    temp_path = os.path.join(TEMP_DIR, f"{session_id}_{file.filename}")
    
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        raw_text, filename, encoding = extract_text_from_file(temp_path)
        metadata, clean_body = clean_and_extract_metadata(raw_text, default_title=file.filename)
        chapters = parse_chapters(clean_body)
        
        # Save state
        conversion_sessions[session_id] = {
            "metadata": metadata,
            "chapters": chapters,
            "temp_path": temp_path,
            "original_filename": file.filename
        }
        
        return JSONResponse({
            "session_id": session_id,
            "metadata": metadata,
            "chapters_count": len(chapters),
            "encoding": encoding,
            "first_chapters": [c.title for c in chapters[:5]]
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

class ConvertRequest(BaseModel):
    session_id: str
    title: str
    author: str
    description: str
    format: str = "epub"

@app.post("/api/convert")
async def convert(req: ConvertRequest, background_tasks: BackgroundTasks):
    if req.session_id not in conversion_sessions:
        return JSONResponse({"error": "Session not found"}, status_code=404)
        
    session = conversion_sessions[req.session_id]
    
    # Update metadata
    session['metadata']['title'] = req.title
    session['metadata']['author'] = req.author
    session['metadata']['description'] = req.description
    
    # Generate cover
    cover_bytes = generate_cover(req.title, req.author)
    
    exporter = Exporter(session['metadata'], session['chapters'], cover_bytes)
    
    out_filename = f"{req.title}.{req.format}"
    # Sanitizing filename
    out_filename = "".join(c for c in out_filename if c.isalnum() or c in " ._-").strip()
    out_path = os.path.join(OUTPUT_DIR, f"{req.session_id}_{out_filename}")
    
    try:
        if req.format == 'epub':
            exporter.export_epub(out_path)
        elif req.format == 'txt':
            exporter.export_txt(out_path)
        elif req.format == 'html':
            exporter.export_html(out_path)
            
        return JSONResponse({"download_url": f"/api/download/{req.session_id}/{out_filename}"})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/api/download/{session_id}/{filename}")
async def download(session_id: str, filename: str):
    file_path = os.path.join(OUTPUT_DIR, f"{session_id}_{filename}")
    if os.path.exists(file_path):
        return FileResponse(file_path, filename=filename, media_type="application/octet-stream")
    return JSONResponse({"error": "File not found"}, status_code=404)

