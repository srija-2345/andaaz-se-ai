
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from pathlib import Path
import shutil
import uuid

from app.services.transcription import transcribe_audio
from app.services.recipe_generation import generate_recipe

router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {
    "audio/mpeg",
    "audio/wav",
    "audio/x-wav",
    "audio/mp4",
    "audio/x-m4a",
    "audio/webm"
}

ALLOWED_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".webm"
}


@router.post("/upload")
async def upload_recipe(
    recipe_name: str = Form(...),
    audio: UploadFile = File(...)
):
    if not recipe_name.strip():
        raise HTTPException(
            status_code=400,
            detail="Recipe name cannot be empty"
        )

    content_type = (
        audio.content_type or ""
    ).split(";")[0].strip().lower()

    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format"
        )

    extension = Path(audio.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only MP3, WAV, M4A and WebM files are supported"
        )

    file_name = f"{uuid.uuid4()}{extension}"
    file_path = UPLOAD_DIR / file_name

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

    except OSError:
        raise HTTPException(
            status_code=500,
            detail="Unable to save audio file"
        )

    finally:
        await audio.close()

    return {
        "message": "Recipe audio uploaded successfully",
        "recipe_name": recipe_name.strip(),
        "file_name": file_name
    }


@router.post("/transcribe/{file_name}")
def transcribe_recipe(
    file_name: str,
    recipe_name: str = Query(default="Family Recipe")
):
    file_name = Path(file_name).name
    file_path = UPLOAD_DIR / file_name

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Audio file not found"
        )

    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format"
        )

    try:
        transcription = transcribe_audio(str(file_path))
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {str(error)}"
        )

    transcript = transcription["transcript"]

    try:
        recipe = generate_recipe(
            transcript=transcript,
            recipe_title=recipe_name
        )

        recipe_error = None

    except Exception as error:
        recipe = None
        recipe_error = str(error)

    return {
        "file_name": file_name,
        "transcript": transcript,
        "detected_language": transcription["detected_language"],
        "language_probability": transcription["language_probability"],
        "recipe": recipe,
        "recipe_generation_error": recipe_error
    }
