
from faster_whisper import WhisperModel

model = None


def get_model():
    global model

    if model is None:
        model = WhisperModel(
            "small",
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            num_workers=1
        )

    return model


def transcribe_audio(file_path: str):
    whisper_model = get_model()

    segments, information = whisper_model.transcribe(
        file_path,
        task="transcribe",
        language=None,
        multilingual=True,
        beam_size=3,
        best_of=3,
        temperature=0.0,
        vad_filter=True,
        vad_parameters={
            "min_silence_duration_ms": 500,
            "speech_pad_ms": 400
        },
        condition_on_previous_text=True,
        word_timestamps=False
    )

    transcript_segments = []
    timestamped_segments = []

    for segment in segments:
        text = segment.text.strip()

        if text:
            transcript_segments.append(text)

            timestamped_segments.append({
                "start_seconds": round(segment.start, 2),
                "end_seconds": round(segment.end, 2),
                "text": text
            })

    return {
        "transcript": " ".join(transcript_segments),
        "segments": timestamped_segments,
        "detected_language": information.language,
        "language_probability": information.language_probability
    }
