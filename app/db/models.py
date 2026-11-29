from datetime import date, datetime
from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, LargeBinary, MetaData, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SCHEMA = "coveragesignal"


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)


class Case(Base):
    __tablename__ = "cases"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    beneficiary_id: Mapped[str] = mapped_column(String(100), unique=True)
    beneficiary_name: Mapped[str] = mapped_column(String(200))
    renewal_due_date: Mapped[date] = mapped_column(Date, index=True)
    renewal_status: Mapped[str] = mapped_column(String(50), index=True)
    assigned_caseworker: Mapped[str] = mapped_column(String(120), index=True)
    reference_date: Mapped[date] = mapped_column(Date)
    seed_version: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSONB)
    __table_args__ = (CheckConstraint("id ~ '^CASE-[0-9]{3}$'", name="synthetic_case_id"),)


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey(f"{SCHEMA}.cases.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(2000))
    due_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    note: Mapped[str | None] = mapped_column(Text)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (CheckConstraint("status IN ('Pending','Completed')", name="task_status"),)


class CaseEvent(Base):
    __tablename__ = "case_events"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    case_id: Mapped[str | None] = mapped_column(String(100), index=True)  # retained across reset; intentionally no FK
    kind: Mapped[str] = mapped_column(String(40), index=True)
    actor: Mapped[str] = mapped_column(String(40))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    payload: Mapped[dict] = mapped_column(JSONB)


class PolicyDocument(Base):
    __tablename__ = "policy_documents"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    pages: Mapped[list] = mapped_column(JSONB)
    content: Mapped[bytes | None] = mapped_column(LargeBinary)
    fictional: Mapped[bool]
    details: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"))


class RuleVersion(Base):
    __tablename__ = "rule_versions"
    rule_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(30))
    effective_date: Mapped[date] = mapped_column(Date)
    data: Mapped[dict] = mapped_column(JSONB)
    __table_args__ = (
        CheckConstraint("version > 0", name="positive_rule_version"),
        CheckConstraint("status IN ('draft','needs_review','approved','rejected','superseded')", name="rule_status"),
        Index("one_approved_rule_version", "rule_id", unique=True, postgresql_where=text("status = 'approved'")),
    )


class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey(f"{SCHEMA}.cases.id", ondelete="CASCADE"), index=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    data: Mapped[dict] = mapped_column(JSONB)
