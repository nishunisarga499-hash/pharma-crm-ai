from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.api import interactions, search, chat

settings = get_settings()

app = FastAPI(
    title="Pharma CRM - AI-first Workflow",
    description="LangGraph-powered CRM assistant for pharma sales reps",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables on startup (fine for this assignment's scope; use Alembic
# migrations if this were going to production).
Base.metadata.create_all(bind=engine)

app.include_router(interactions.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/")
def root():
    return {"status": "ok", "service": "pharma-crm-backend"}


@app.get("/health")
def health():
    return {"status": "healthy"}
