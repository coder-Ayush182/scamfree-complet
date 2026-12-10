from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.api.routes import analyze, assistant, auth, dashboard


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables, load ML models
    Base.metadata.create_all(bind=engine)
    from app.ml.model_manager import model_manager
    model_manager.load_all()
    print("FraDec API started")
    yield
    # Shutdown
    print("FraDec API shutting down")


app = FastAPI(
    title="FraDec API",
    description="AI-Powered Unified Scam Detection Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(analyze.router, prefix="/api/analyze", tags=["Analysis"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(
    assistant.router,
    prefix="/api/assistant",
    tags=["AI Assistant"]
)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, exc: RequestValidationError):
    details = [
        {key: issue[key] for key in ("type", "loc", "msg")}
        for issue in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


@app.get("/")
async def root():
    return {"status": "ok", "app": settings.APP_NAME, "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
