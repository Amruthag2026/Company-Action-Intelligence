import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

_db = os.getenv("DATABASE_URL", "sqlite:///./cai.db")
if _db.startswith("postgres://"):
    _db = _db.replace("postgres://", "postgresql+psycopg2://", 1)
elif _db.startswith("postgresql://"):
    _db = _db.replace("postgresql://", "postgresql+psycopg2://", 1)
DATABASE_URL = _db

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock").lower()   # gemini | openai | mock
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
API_KEY = os.getenv("API_KEY", "")                         # protects the n8n webhook endpoint
PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"

# What WE sell. Fit is scored against this. Edit freely.
SELLER = {
    "offer": "AI workflow automation and system-integration services",
    "target_industries": "B2B SaaS, AI, fintech, dev tools, data/cloud infrastructure",
    "target_size": "50-500 employees",
    "target_tech": "APIs, cloud, AI/LLM products",
}
