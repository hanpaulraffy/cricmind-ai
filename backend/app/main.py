from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.ask import router as ask_router
from app.api.health import router as health_router
from app.api.matches import router as matches_router
from app.api.players import router as players_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="0.3.0",
    description="CricMind AI Backend API — Module 3 (Bilingual Groq AI Brain)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return structured JSON errors with helpful suggestions without leaking internals."""
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected server error occurred.",
            "suggestion": "Check the backend logs or verify your request parameters and try again.",
        },
    )


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint pointing callers to the health check and API docs."""
    return {
        "message": "CricMind AI API is running.",
        "health": "/api/health",
        "docs": "/docs",
    }


app.include_router(health_router, prefix="/api")
app.include_router(players_router, prefix="/api")
app.include_router(matches_router, prefix="/api")
app.include_router(ask_router, prefix="/api")
