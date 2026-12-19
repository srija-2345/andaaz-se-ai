
from pathlib import Path
import shutil
import uuid

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_audio_locally(audio_file, extension: str) -> str:
    file_name = f"{uuid.uuid4()}{extension}"
    file_path = UPLOAD_DIR / file_name

    with file_path.open("wb") as destination:
        shutil.copyfileobj(audio_file, destination)

    return str(file_path)
