# Andaaz Se AI

**Preserving family recipes through speech, video, and AI.**

Andaaz Se AI transforms cooking videos featuring family members into structured, beginner-friendly recipes. It combines speech transcription, visual observations, and AI-powered recipe generation to preserve not only the ingredients and instructions, but also the informal cooking cues that make traditional recipes special.

## Problem

Traditional recipes are often taught through demonstrations and informal instructions such as "thoda sa" or "cook until it looks right." These details can be difficult to capture in conventional written recipes.

Andaaz Se AI aims to preserve these instructions while connecting spoken explanations with relevant visual evidence from the cooking video.

## Features

- **Video Processing:** Upload a cooking video for processing.
- **Speech Transcription:** Convert spoken instructions into timestamped transcript segments using Faster-Whisper.
- **Visual Analysis:** Analyze selected video frames using Qwen2.5-VL through Ollama.
- **AI Recipe Generation:** Use a Strands Agent with an Ollama language model to generate structured recipes.
- **Speech-to-Step Alignment:** Associate recipe instructions with approximate speech timestamps.
- **Visual Evidence:** Display nearby video frames alongside cooking steps.
- **Quantity Preservation:** Retain quantities explicitly mentioned in speech and flag missing quantities instead of inventing them.
- **Uncertainty Handling:** Highlight information that needs confirmation.

## Technology Stack

**Frontend**
- React
- JavaScript
- CSS

**Backend**
- Python
- FastAPI
- Faster-Whisper
- Strands Agents
- Ollama

**AI Models**
- Qwen2.5 3B
- Qwen2.5-VL 3B

**Video Processing**
- PyAV
- Frame extraction
- Audio extraction

## Architecture

1. The user uploads a cooking video and enters a recipe name.
2. The backend extracts audio and video frames.
3. Faster-Whisper transcribes the audio into timestamped speech segments.
4. Qwen2.5-VL analyzes selected frames for visible cooking evidence.
5. A Strands Agent processes the transcript and visual observations.
6. Recipe ingredients, instructions, timestamps, and uncertainties are structured.
7. The React frontend displays the generated recipe with nearby video frames.

## Run Locally

### Prerequisites

- Python
- Node.js and npm
- Ollama
- Git

Pull the required Ollama models:

```bash
ollama pull qwen2.5:3b
ollama pull qwen2.5vl:3b
```

### Backend

Open a terminal in the project directory:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app
```

Backend API: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Current Limitations

- Speech-to-step alignment uses approximate timestamp matching.
- Visual analysis examines selected frames rather than every frame.
- A nearby frame does not necessarily prove that the corresponding action occurred.
- Informal quantities and ambiguous instructions may require human confirmation.
- The current implementation uses local storage; Amazon S3 integration is pending.
- Transcription currently uses Faster-Whisper, not Amazon Transcribe.
- Processing speed depends on local hardware and model inference performance.

## Project Status

The local application and AI processing workflow are under development. End-to-end validation with a real family cooking video is still pending.

**The goal is not to invent a recipe, but to preserve the cook's actual words, actions, and uncertainty.**