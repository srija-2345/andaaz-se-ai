# Andaaz Se AI 🍲

### Preserving Family Recipes, One Story at a Time

Andaaz Se AI is an AI-powered recipe preservation application that transforms family cooking videos into structured, beginner-friendly recipes.

It focuses on capturing not just *what* a person says while cooking, but also the visual context behind their instructions — including cooking actions, sensory cues, gestures, and informal measurements such as "thoda sa".

The goal is to preserve the knowledge and intuition behind traditional family recipes while making them easier for anyone to follow.

## 🎯 Problem Statement

Traditional recipes are often passed down through conversations and demonstrations rather than written measurements.

Instructions such as "add a little", "cook until it looks like this", or "wait until the colour changes" can be difficult for beginners to interpret.

Andaaz Se AI explores how speech transcription and visual analysis can help convert these informal cooking demonstrations into structured recipes without inventing missing information.

## ✨ Key Features

- **Video Upload:** Upload a family cooking video for processing.
- **Speech Transcription:** Extract spoken instructions with timestamps using Faster-Whisper.
- **Visual Analysis:** Analyze selected video frames using Qwen2.5-VL.
- **Recipe Generation:** Convert spoken instructions into structured ingredients and cooking steps using a Strands Agent.
- **Timestamp Alignment:** Associate recipe steps with approximate timestamps from the original narration.
- **Visual Evidence:** Display nearby video frames alongside cooking instructions.
- **Quantity Preservation:** Preserve informal quantities and avoid inventing exact measurements.
- **Uncertainty Handling:** Highlight missing quantities and information that needs human verification.

## 🏗️ Architecture

```text
                  Cooking Video
                       |
                       v
                 Video Upload
                       |
              +--------+--------+
              |                 |
              v                 v
        Audio Extraction    Frame Extraction
              |                 |
              v                 v
        Faster-Whisper      Qwen2.5-VL
        Transcription       Visual Analysis
              |                 |
              +--------+--------+
                       |
                       v
              Timestamp Alignment
                       |
                       v
                 Strands Agent
                       |
                       v
              Structured Recipe
                       |
                       v
                React Frontend
```

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS |
| Backend | Python, FastAPI |
| Speech Processing | Faster-Whisper |
| Visual Analysis | Qwen2.5-VL |
| AI Agent | Strands Agents |
| Local Model Runtime | Ollama |
| Video Processing | PyAV |
| Image Processing | OpenCV |
| Cloud Storage | Amazon S3 planned; currently local storage |

## 📂 Project Structure

```text
andaaz-se-ai/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── core/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── uploads/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   │
│   └── package.json
│
├── .gitignore
└── README.md
```

## ⚙️ Local Setup

### Prerequisites

- Python 3.13 or compatible Python environment
- Node.js and npm
- Ollama
- Git

### 1. Clone the repository

```bash
git clone https://github.com/srija-2345/andaaz-se-ai.git
cd andaaz-se-ai
```

### 2. Download the Ollama models

```bash
ollama pull qwen2.5:3b
ollama pull qwen2.5vl:3b
```

Ensure Ollama is running locally.

### 3. Set up the backend

Open a terminal in the project root:

```bash
cd backend
python -m venv venv
```

Activate the environment on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 4. Set up the frontend

Open another terminal in the project root:

```bash
cd frontend
npm install
npm run dev
```

Open:

`http://localhost:5173`

## 🔍 Important Design Considerations

Andaaz Se AI aims to preserve the original cooking context rather than generate an idealized recipe.

- Spoken quantities should not be replaced with guessed measurements.
- Visual observations should describe only what can actually be seen.
- Approximate timestamp alignment should not be treated as exact synchronization.
- Missing or ambiguous information should be surfaced for human verification.
- Original cooking videos remain the source of evidence.

## ⚠️ Current Limitations

- Speech recognition may be imperfect, especially with Telugu, Hindi, and English code-switching.
- Visual analysis currently uses selected frames rather than continuous video understanding.
- Speech-to-step alignment is approximate and may associate multiple steps with the same speech segment.
- Amazon S3 storage has not yet been integrated; uploaded media is currently stored locally.
- Faster-Whisper is used for transcription; Amazon Transcribe is not currently integrated.
- Visual observations and generated recipes require human verification.

## 🚀 Future Improvements

- Integrate Amazon Transcribe for cloud-based speech recognition.
- Integrate Amazon S3 for persistent video, audio, and frame storage.
- Improve multilingual Telugu, Hindi, and English transcription.
- Improve gesture and informal quantity interpretation.
- Introduce more accurate audio-video synchronization.
- Add recipe export and sharing capabilities.

## 💡 Vision

Family recipes carry more than ingredients and measurements. They preserve memories, techniques, culture, and generations of cooking experience.

Andaaz Se AI aims to make that knowledge easier to preserve, understand, and pass on.

**Because some of the best recipes were never written down.**
