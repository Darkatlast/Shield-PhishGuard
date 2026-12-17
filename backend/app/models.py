from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from .db import Base


def now():
    return datetime.now(timezone.utc)


group_members = Table(
    "group_members", Base.metadata,
    Column("group_id", ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True),
    Column("target_id", ForeignKey("targets.id", ondelete="CASCADE"), primary_key=True),
)


class Target(Base):
    __tablename__ = "targets"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    first_name = Column(String(100), default="")
    last_name = Column(String(100), default="")
    department = Column(String(100), default="")
    created_at = Column(DateTime(timezone=True), default=now)


class Group(Base):
    __tablename__ = "groups"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    targets = relationship("Target", secondary=group_members, lazy="selectin")


class Template(Base):
    __tablename__ = "templates"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    sender_name = Column(String(120), nullable=False)
    sender_email = Column(String(255), nullable=False)
    subject = Column(String(255), nullable=False)
    # Placeholders: {{FirstName}} {{LastName}} {{Email}} {{URL}} {{Tracker}}
    body_html = Column(Text, nullable=False)
    landing_form = Column(Boolean, default=False)  # show a fake sign-in form (values are never stored)


class TrainingModule(Base):
    __tablename__ = "training_modules"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    content_html = Column(Text, nullable=False)


class Campaign(Base):
    __tablename__ = "campaigns"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)
    template_id = Column(ForeignKey("templates.id"), nullable=False)
    group_id = Column(ForeignKey("groups.id"), nullable=False)
    training_module_id = Column(ForeignKey("training_modules.id"), nullable=True)
    authorised = Column(Boolean, default=False, nullable=False)
    authorised_by = Column(String(120), default="")
    status = Column(String(20), default="draft")  # draft | sending | sent
    created_at = Column(DateTime(timezone=True), default=now)
    launched_at = Column(DateTime(timezone=True))
    template = relationship("Template", lazy="joined")
    group = relationship("Group", lazy="joined")
    results = relationship("Result", back_populates="campaign", cascade="all, delete-orphan", lazy="selectin")


class Result(Base):
    __tablename__ = "results"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    target_id = Column(ForeignKey("targets.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(64), unique=True, nullable=False, index=True)
    send_status = Column(String(20), default="queued")  # queued | sent | failed
    send_error = Column(String(255), default="")
    sent_at = Column(DateTime(timezone=True))
    opened_at = Column(DateTime(timezone=True))
    clicked_at = Column(DateTime(timezone=True))
    submitted_at = Column(DateTime(timezone=True))
    reported_at = Column(DateTime(timezone=True))
    campaign = relationship("Campaign", back_populates="results")
    target = relationship("Target", lazy="joined")
    __table_args__ = (UniqueConstraint("campaign_id", "target_id"),)


class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    result_id = Column(ForeignKey("results.id", ondelete="CASCADE"), nullable=False)
    kind = Column(String(20), nullable=False)  # open | click | submit | report | training
    ip = Column(String(64), default="")
    user_agent = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), default=now)


class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(Integer, primary_key=True)
    target_id = Column(ForeignKey("targets.id", ondelete="CASCADE"), nullable=False)
    module_id = Column(ForeignKey("training_modules.id"), nullable=False)
    result_id = Column(ForeignKey("results.id", ondelete="CASCADE"), nullable=False, unique=True)
    assigned_at = Column(DateTime(timezone=True), default=now)
    completed_at = Column(DateTime(timezone=True))
    module = relationship("TrainingModule", lazy="joined")


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    actor = Column(String(120), nullable=False)
    action = Column(String(120), nullable=False)
    detail = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=now)
