"""Database tables for SewSmart v1.0."""
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    role = Column(String(10), nullable=False)  # "customer" or "tailor"
    created_at = Column(DateTime, default=datetime.utcnow)

    tailor_profile = relationship("TailorProfile", back_populates="user", uselist=False)


class TailorProfile(Base):
    __tablename__ = "tailor_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    city = Column(String(60), default="")
    experience_years = Column(Integer, default=0)
    categories = Column(String(200), default="")  # comma separated, e.g. "shalwar kameez,bridal"
    bio = Column(Text, default="")

    user = relationship("User", back_populates="tailor_profile")
    prices = relationship("GarmentPrice", back_populates="tailor", cascade="all, delete-orphan")
    portfolio = relationship("PortfolioItem", back_populates="tailor", cascade="all, delete-orphan")


class GarmentPrice(Base):
    __tablename__ = "garment_prices"
    id = Column(Integer, primary_key=True)
    tailor_id = Column(Integer, ForeignKey("tailor_profiles.id"))
    garment_type = Column(String(60), nullable=False)
    price = Column(Integer, nullable=False)  # PKR

    tailor = relationship("TailorProfile", back_populates="prices")


class PortfolioItem(Base):
    __tablename__ = "portfolio_items"
    id = Column(Integer, primary_key=True)
    tailor_id = Column(Integer, ForeignKey("tailor_profiles.id"))
    title = Column(String(100), default="")
    image_url = Column(String(300), nullable=False)

    tailor = relationship("TailorProfile", back_populates="portfolio")


class Design(Base):
    __tablename__ = "designs"
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("users.id"))
    filename = Column(String(200), nullable=False)
    url = Column(String(300), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("users.id"))
    tailor_id = Column(Integer, ForeignKey("tailor_profiles.id"))
    design_id = Column(Integer, ForeignKey("designs.id"), nullable=True)
    garment_type = Column(String(60), nullable=False)
    price = Column(Integer, nullable=False)
    measurements = Column(Text, default="{}")  # JSON text
    status = Column(String(20), default="Pending")
    reject_reason = Column(String(200), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    history = relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan",
                           order_by="OrderStatusHistory.changed_at")


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    status = Column(String(20), nullable=False)
    changed_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="history")


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    sender_id = Column(Integer, ForeignKey("users.id"))
    receiver_id = Column(Integer, ForeignKey("users.id"))
    text = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)


class Review(Base):
    __tablename__ = "reviews"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), unique=True)
    customer_id = Column(Integer, ForeignKey("users.id"))
    tailor_id = Column(Integer, ForeignKey("tailor_profiles.id"))
    rating = Column(Float, nullable=False)
    comment = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
