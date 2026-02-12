"""AI Clinical Trial Eligibility & Exclusion Contradiction Engine - FastAPI Backend."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import auth_router, eligibility_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    from app.database import init_db

    init_db()
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title="Clinical Trial Eligibility Engine",
    description="AI-powered eligibility and exclusion contradiction analysis for clinical trials",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://.*\.vercel\.app",  # allow all Vercel preview/production deploys
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(eligibility_router.router)


@app.get("/")
def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Clinical Trial Eligibility Engine API"}


@app.get("/health")
def health():
    """Health check for deployment."""
    return {"status": "healthy"}
