
import base64
import json
import re
import time

from pathlib import Path

import cv2
import requests


OLLAMA_URL = "http://localhost:11434/api/chat"
VISION_MODEL = "qwen2.5vl:3b"

MAX_FRAMES = 3
IMAGE_WIDTH = 448
JPEG_QUALITY = 60
REQUEST_TIMEOUT = 180

UNAVAILABLE_OBSERVATION = "No reliable cooking observation available."


def parse_visual_response(response_text: str):
    if not isinstance(response_text, str):
        return {
            "is_relevant": False,
            "observation": UNAVAILABLE_OBSERVATION
        }

    text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response_text.strip(),
        flags=re.IGNORECASE
    ).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        return {
            "is_relevant": False,
            "observation": UNAVAILABLE_OBSERVATION
        }

    try:
        result = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return {
            "is_relevant": False,
            "observation": UNAVAILABLE_OBSERVATION
        }

    if not isinstance(result, dict):
        return {
            "is_relevant": False,
            "observation": UNAVAILABLE_OBSERVATION
        }

    relevant = result.get("is_relevant") is True
    observation = result.get("observation")

    if not isinstance(observation, str) or not observation.strip():
        relevant = False
        observation = UNAVAILABLE_OBSERVATION

    observation = observation.strip()

    if not relevant:
        observation = (
            "No clear cooking activity visible."
        )

    words = observation.split()

    if len(words) > 30:
        observation = " ".join(words[:30])

    return {
        "is_relevant": relevant,
        "observation": observation
    }


def analyze_frame(image_path: str, timestamp: float):
    start_time = time.perf_counter()

    image = cv2.imread(str(image_path))

    if image is None:
        raise FileNotFoundError(
            f"Could not read frame: {image_path}"
        )

    height, width = image.shape[:2]

    if width > IMAGE_WIDTH:
        new_height = max(
            1,
            int(height * IMAGE_WIDTH / width)
        )

        image = cv2.resize(
            image,
            (IMAGE_WIDTH, new_height),
            interpolation=cv2.INTER_AREA
        )

    success, encoded_image = cv2.imencode(
        ".jpg",
        image,
        [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
    )

    if not success:
        raise ValueError("Could not encode video frame.")

    image_data = base64.b64encode(
        encoded_image
    ).decode("utf-8")

    prompt = f"""
You are analyzing one frame from a family cooking video.

Frame timestamp: {timestamp} seconds.

Your task is to identify only what is clearly visible.

A relevant frame must provide direct visual evidence of:
- Food or ingredients being prepared.
- A person handling ingredients or cooking utensils.
- Food inside a cooking vessel.
- A clearly visible change in food appearance or texture.

An irrelevant frame includes:
- A person's face without visible cooking.
- Clothing or unrelated objects.
- Kitchen background without useful cooking evidence.
- Food or utensils that are too obstructed to identify clearly.

Return a JSON object with exactly these fields:

{{
  "is_relevant": true,
  "observation": "A short description of directly visible evidence."
}}

Strict rules:
- Describe what is visible, not what you assume happened.
- Do not infer an action from an object merely being present.
- Do not guess ingredient names, quantities, or measurements.
- Do not claim that food is boiling, frying, cooked, or ready unless
  the visual evidence clearly supports that observation.
- Do not infer an action from a previous or future frame.
- Do not describe faces, clothing, or unrelated background.
- If uncertain, set is_relevant to false.
- Keep the observation under 30 words.
- Return JSON only.
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": VISION_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [image_data]
                }
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0,
                "num_predict": 100
            }
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    response_data = response.json()

    message = response_data.get("message", {})

    if not isinstance(message, dict):
        raise ValueError("Invalid Ollama response structure.")

    result = parse_visual_response(
        message.get("content", "")
    )

    elapsed = time.perf_counter() - start_time

    print(
        f"Frame {timestamp}s analyzed in "
        f"{elapsed:.2f}s | "
        f"Relevant: {result['is_relevant']}"
    )

    return {
        "timestamp_seconds": timestamp,
        "is_relevant": result["is_relevant"],
        "observation": result["observation"]
    }


def analyze_video_frames(frames: list, video_path: str):
    if not frames:
        return []

    video_name = Path(video_path).stem

    frame_directory = (
        Path("uploads") / "frames" / video_name
    )

    if len(frames) > MAX_FRAMES:
        indexes = [
            round(
                i * (len(frames) - 1) / (MAX_FRAMES - 1)
            )
            for i in range(MAX_FRAMES)
        ]

        selected_frames = [
            frames[index]
            for index in indexes
        ]
    else:
        selected_frames = frames

    observations = []

    print(
        f"Analyzing {len(selected_frames)} "
        f"of {len(frames)} extracted frames..."
    )

    for frame in selected_frames:
        timestamp = frame.get("timestamp_seconds", 0)

        try:
            file_name = frame["file_name"]

            image_path = frame_directory / file_name

            observation = analyze_frame(
                str(image_path),
                timestamp
            )

            observations.append(observation)

        except (
            requests.RequestException,
            OSError,
            ValueError,
            KeyError,
            TypeError
        ) as error:

            print(
                f"Visual analysis failed at "
                f"{timestamp}s: {error}"
            )

            observations.append({
                "timestamp_seconds": timestamp,
                "is_relevant": False,
                "observation": "Visual analysis unavailable."
            })

    relevant_count = sum(
        item["is_relevant"]
        for item in observations
    )

    print(
        f"Visual analysis completed: "
        f"{relevant_count}/{len(observations)} "
        f"relevant frames."
    )

    return observations
