from typing import Optional, Literal
from pydantic import BaseModel, Field

class Score(BaseModel):
    level: float = Field(ge=0, le=1)
    reason: str = "Unknown"

class Event(BaseModel):
    text: str
    type: str = "other"          # product_launch|funding|partnership|leadership|expansion|other
    date: Optional[str] = None
    source_url: Optional[str] = None

class Persona(BaseModel):
    persona: str
    why: str
    relevance: float = Field(default=0.5, ge=0, le=1)
    name: Optional[str] = None   # only if literally present in the source text

class Analysis(BaseModel):
    company_name: str
    industry: Optional[str] = None
    description: Optional[str] = None
    business_model: Optional[str] = None
    location: Optional[str] = None
    employee_count: Optional[int] = None
    open_jobs: Optional[int] = None
    products: list[str] = []
    growth_signals: list[str] = []
    technology_signals: list[str] = []
    hiring_signals: list[str] = []
    recent_events: list[Event] = []
    potential_opportunities: list[str] = []
    recommended_personas: list[Persona] = []
    confidence: Literal["high", "medium", "low", "unknown"] = "unknown"
    scores: dict[str, Score] = {}
    # Added by our code (not by the LLM): how this result was produced, what could not be verified, what is missing
    analysis_mode: Literal["ai", "mock"] = "ai"
    warnings: list[str] = []
    missing_info: list[str] = []

class AnalyzeIn(BaseModel):
    website: str

class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=500)

class OutreachIn(BaseModel):
    contact_id: Optional[int] = None

class StatusIn(BaseModel):
    status: Literal["open", "done", "snoozed", "dismissed"]
