from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.config import get_settings
from app.database import Base, engine
from app.api import auth, interactions, search, chat
from app import models  # noqa: F401 - ensure all ORM models are registered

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

# Create tables on startup (fine for this portfolio scope; use Alembic
# migrations for production).
Base.metadata.create_all(bind=engine)


def _ensure_owner_id_column():
    """Backfill owner_id column on existing interaction tables created before auth."""
    inspector = inspect(engine)
    if "interaction" in inspector.get_table_names():
        columns = {c["name"] for c in inspector.get_columns("interaction")}
        if "owner_id" not in columns:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE interaction ADD COLUMN owner_id INTEGER"))


_ensure_owner_id_column()

app.include_router(auth.router, prefix="/api")
app.include_router(interactions.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/")
def root():
    return {"status": "ok", "service": "pharma-crm-backend"}


@app.get("/health")
def health():
    return {"status": "healthy"}
