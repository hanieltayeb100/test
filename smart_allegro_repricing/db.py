"""Database setup and ORM models for the repricing system."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from config import load_config


class Base(DeclarativeBase):
    """Base declarative class for SQLAlchemy models."""


class Product(Base):
    """Product from Allegro that should be repriced."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offer_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    product_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    min_price: Mapped[float] = mapped_column(Float, nullable=False)
    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    last_update: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pricing_strategy: Mapped[str] = mapped_column(String(32), nullable=False, default="conservative")

    competitors: Mapped[list["Competitor"]] = relationship(back_populates="product", cascade="all,delete")
    price_logs: Mapped[list["PriceLog"]] = relationship(back_populates="product", cascade="all,delete")


class Competitor(Base):
    """Snapshot of competitor price for one internal product."""

    __tablename__ = "competitors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    competitor_price: Mapped[float] = mapped_column(Float, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    product: Mapped[Product] = relationship(back_populates="competitors")


class PriceLog(Base):
    """Audit entry for each price change."""

    __tablename__ = "price_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    old_price: Mapped[float] = mapped_column(Float, nullable=False)
    new_price: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    product: Mapped[Product] = relationship(back_populates="price_logs")


cfg = load_config()
engine = create_engine(cfg["database_url"], echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> None:
    """Create database tables if they do not exist."""
    Base.metadata.create_all(bind=engine)
