from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from .db import Base

def now(): return datetime.utcnow()

class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    website = Column(String(300), unique=True, nullable=False)
    industry = Column(String(200)); description = Column(Text); location = Column(String(200))
    business_model = Column(String(100)); employee_count = Column(Integer)
    confidence = Column(String(10), default="unknown")          # high|medium|low|unknown
    is_demo = Column(Boolean, default=False)
    action_status = Column(String(20), default="open")          # open|done|snoozed|dismissed
    analysis = Column(JSON, default=dict)                       # full validated LLM output
    conflicts = Column(JSON, default=list)                      # resolved data conflicts
    created_at = Column(DateTime, default=now); updated_at = Column(DateTime, default=now, onupdate=now)
    snapshots = relationship("Snapshot", cascade="all,delete", order_by="Snapshot.taken_at")
    opportunities = relationship("Opportunity", cascade="all,delete", order_by="Opportunity.scored_at")
    contacts = relationship("Contact", cascade="all,delete")
    triggers = relationship("Trigger", cascade="all,delete", order_by="Trigger.detected_at.desc()")
    sources = relationship("Source", cascade="all,delete")
    outreach = relationship("Outreach", cascade="all,delete", order_by="Outreach.created_at.desc()")

class Snapshot(Base):  # append-only history, used for trigger detection
    __tablename__ = "company_snapshots"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    taken_at = Column(DateTime, default=now)
    employee_count = Column(Integer); open_jobs = Column(Integer); product_count = Column(Integer)
    data = Column(JSON, default=dict)   # {products:[], events:[{text,type}], noise:[]}

class Opportunity(Base):
    __tablename__ = "opportunities"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    total = Column(Float); components = Column(JSON); confidence = Column(String(10))
    scored_at = Column(DateTime, default=now)

class Contact(Base):
    __tablename__ = "contacts"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    name = Column(String(200))          # only if found on the company's own site; else null
    persona = Column(String(200)); relevance = Column(Float); reasoning = Column(Text)
    source = Column(String(300))

class Outreach(Base):
    __tablename__ = "outreach"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=True)
    message = Column(Text); context_used = Column(JSON); created_at = Column(DateTime, default=now)

class Trigger(Base):
    __tablename__ = "triggers"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    type = Column(String(50)); importance = Column(String(10))   # high|medium|low
    is_noise = Column(Boolean, default=False)
    description = Column(Text); old_value = Column(String(200)); new_value = Column(String(200))
    recommended_action = Column(Text); persona = Column(String(100))
    confidence = Column(String(10), default="medium")
    detected_at = Column(DateTime, default=now)

class Source(Base):
    __tablename__ = "sources"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    source_name = Column(String(200)); source_url = Column(String(500)); source_type = Column(String(50))
    retrieved_at = Column(DateTime, default=now); reliability = Column(String(10))
