
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.recipes import router as recipes_router
from app.api.videos import router as videos_router

from pathlib import Path


UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(
    title="Andaaz Se AI",
    description="AI-powered traditional recipe preservation assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(
    recipes_router,
    prefix="/api/recipes",
    tags=["Recipes"]
)

app.include_router(
    videos_router,
    prefix="/api/videos",
    tags=["Videos"]
)

app.mount(
    "/media",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="media"
)


@app.get("/")
def home():
    return {"message": "Welcome to Andaaz Se AI"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Andaaz Se AI"
    }
