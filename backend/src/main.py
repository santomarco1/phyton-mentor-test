from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .routes import analyze, chat

load_dotenv()

app = FastAPI(
    title="Project Mentor API",
    description="AI Agent per analisi codebase",
    version="1.0.0"
)

# CORS per React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(analyze.router, prefix="/api", tags=["analyze"])
app.include_router(chat.router, prefix="/api", tags=["chat"])


@app.get("/")
async def root():
    return {"status": "ok", "message": "Project Mentor API running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.on_event("startup")
async def list_routes():
    for route in app.routes:
        if hasattr(route, "methods"):
            print(f"{route.methods} {route.path}")