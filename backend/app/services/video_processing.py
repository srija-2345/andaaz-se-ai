
import cv2
import av
import wave

from pathlib import Path


UPLOAD_DIR = Path("uploads")
VIDEO_DIR = UPLOAD_DIR / "videos"
FRAME_DIR = UPLOAD_DIR / "frames"
AUDIO_DIR = UPLOAD_DIR / "audio"

FRAME_INTERVAL_SECONDS = 1

for directory in [VIDEO_DIR, FRAME_DIR, AUDIO_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


def process_video(video_path: str):
    video_path = Path(video_path)

    video_name = video_path.stem
    frames_directory = FRAME_DIR / video_name
    frames_directory.mkdir(parents=True, exist_ok=True)

    audio_path = AUDIO_DIR / f"{video_name}.wav"

    capture = cv2.VideoCapture(str(video_path))

    if not capture.isOpened():
        raise ValueError("Unable to open the uploaded video.")

    fps = capture.get(cv2.CAP_PROP_FPS)

    if not fps or fps <= 0:
        capture.release()
        raise ValueError("Unable to determine video frame rate.")

    frame_interval = max(
        1,
        round(fps * FRAME_INTERVAL_SECONDS)
    )

    frame_number = 0
    extracted_frames = []

    try:
        while True:
            success, frame = capture.read()

            if not success:
                break

            if frame_number % frame_interval == 0:
                timestamp = frame_number / fps

                height, width = frame.shape[:2]
                max_width = 1280

                if width > max_width:
                    new_height = int(height * max_width / width)
                    frame = cv2.resize(
                        frame,
                        (max_width, new_height)
                    )

                frame_name = f"frame_{frame_number:08d}.jpg"
                frame_path = frames_directory / frame_name

                saved = cv2.imwrite(
                    str(frame_path),
                    frame,
                    [cv2.IMWRITE_JPEG_QUALITY, 85]
                )

                if saved:
                    extracted_frames.append({
                        "timestamp_seconds": round(timestamp, 2),
                        "file_name": frame_name,
                        "image_url": (
                            f"/media/frames/{video_name}/{frame_name}"
                        )
                    })

            frame_number += 1

    finally:
        capture.release()

    if not extracted_frames:
        raise ValueError("No frames could be extracted from the video.")

    extract_audio(video_path, audio_path)

    return {
        "video_name": video_path.name,
        "audio_file": str(audio_path),
        "audio_url": f"/media/audio/{audio_path.name}",
        "duration_seconds": round(frame_number / fps, 2),
        "total_frames_extracted": len(extracted_frames),
        "frames": extracted_frames
    }


def extract_audio(video_path: Path, audio_path: Path):
    container = None

    try:
        container = av.open(str(video_path))

        if not container.streams.audio:
            raise ValueError("The uploaded video has no audio track.")

        audio_stream = container.streams.audio[0]

        resampler = av.AudioResampler(
            format="s16",
            layout="mono",
            rate=16000
        )

        with wave.open(str(audio_path), "wb") as audio_file:
            audio_file.setnchannels(1)
            audio_file.setsampwidth(2)
            audio_file.setframerate(16000)

            for frame in container.decode(audio_stream):
                resampled_frames = resampler.resample(frame)

                if not isinstance(resampled_frames, list):
                    resampled_frames = [resampled_frames]

                for audio_frame in resampled_frames:
                    if audio_frame is not None:
                        audio_file.writeframes(
                            audio_frame.to_ndarray().tobytes()
                        )

            remaining_frames = resampler.resample(None)

            if not isinstance(remaining_frames, list):
                remaining_frames = [remaining_frames]

            for audio_frame in remaining_frames:
                if audio_frame is not None:
                    audio_file.writeframes(
                        audio_frame.to_ndarray().tobytes()
                    )

    except Exception as error:
        audio_path.unlink(missing_ok=True)
        raise ValueError(
            f"Audio extraction failed: {error}"
        ) from error

    finally:
        if container is not None:
            container.close()
