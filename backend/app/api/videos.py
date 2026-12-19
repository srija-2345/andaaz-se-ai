
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pathlib import Path
import shutil
import uuid
import time

from app.services.video_processing import (
    VIDEO_DIR,
    process_video
)
from app.services.transcription import transcribe_audio
from app.services.visual_analysis import analyze_video_frames
from app.services.recipe_generation import generate_recipe


router = APIRouter()

ALLOWED_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm"
}


@router.post("/upload")
async def upload_video(
    video: UploadFile = File(...),
    recipe_name: str = Form(default="Family Recipe")
):
    extension = Path(video.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video format."
        )

    if not recipe_name.strip():
        raise HTTPException(
            status_code=400,
            detail="Recipe name cannot be empty."
        )

    file_name = f"{uuid.uuid4()}{extension}"
    video_path = VIDEO_DIR / file_name

    try:
        with video_path.open("wb") as buffer:
            shutil.copyfileobj(video.file, buffer)

    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to save uploaded video: {error}"
        ) from error

    finally:
        await video.close()

    total_start = time.perf_counter()

    try:
        stage_start = time.perf_counter()

        video_result = process_video(str(video_path))

        print(
            "VIDEO PROCESSING:",
            round(time.perf_counter() - stage_start, 2),
            "seconds"
        )

        stage_start = time.perf_counter()

        transcription = transcribe_audio(
            video_result["audio_file"]
        )

        print(
            "TRANSCRIPTION STAGE:",
            round(time.perf_counter() - stage_start, 2),
            "seconds"
        )

        if not transcription["transcript"].strip():
            raise ValueError(
                "No speech could be detected in the video."
            )

        stage_start = time.perf_counter()

        visual_observations = analyze_video_frames(
            video_result["frames"],
            str(video_path)
        )

        print(
            "VISUAL ANALYSIS STAGE:",
            round(time.perf_counter() - stage_start, 2),
            "seconds"
        )

        stage_start = time.perf_counter()

        recipe = generate_recipe(
            transcript=transcription["transcript"],
            recipe_title=recipe_name.strip(),
            timestamped_segments=transcription["segments"],
            visual_observations=visual_observations
        )

        print(
            "RECIPE GENERATION:",
            round(time.perf_counter() - stage_start, 2),
            "seconds"
        )

        print(
            "TOTAL PROCESSING TIME:",
            round(time.perf_counter() - total_start, 2),
            "seconds"
        )

        return {
            "message": "Video processed and recipe generated successfully.",
            "video_name": video_result["video_name"],
            "duration_seconds": video_result["duration_seconds"],
            "total_frames_extracted": video_result["total_frames_extracted"],
            "audio_url": video_result["audio_url"],
            "detected_language": transcription["detected_language"],
            "language_probability": transcription["language_probability"],
            "transcript": transcription["transcript"],
            "timestamped_segments": transcription["segments"],
            "frames": video_result["frames"],
            "visual_observations": visual_observations,
            "recipe": recipe
        }

    except Exception as error:
        print(f"VIDEO PROCESSING ERROR: {error}")

        raise HTTPException(
            status_code=500,
            detail=f"Video processing failed: {error}"
        ) from error
