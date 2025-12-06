from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

Base = declarative_base()


class Listing(Base):
    """Demo listing from DealHub marketplace"""
    __tablename__ = "listings"
    
    id = Column(String, primary_key=True)
    item_name = Column(String, nullable=False)
    seller_id = Column(String, nullable=False)
    seller_name = Column(String, nullable=False)
    seller_personality = Column(String, nullable=False)  # e.g., "friendly", "stubborn", "flexible"
    initial_price = Column(Float, nullable=False)
    condition = Column(String, nullable=False)
    shipping_cost = Column(Float, default=0.0)
    free_shipping = Column(Boolean, default=False)
    description = Column(Text)
    image_url = Column(String, nullable=True)  # URL or path to image
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    negotiations = relationship("Negotiation", back_populates="listing")


class Negotiation(Base):
    """Tracks a negotiation session for a set of listings"""
    __tablename__ = "negotiations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    search_query = Column(String, nullable=False)
    status = Column(String, default="pending")  # pending, negotiating, completed, approved, rejected
    best_deal_listing_id = Column(String, ForeignKey("listings.id"), nullable=True)
    best_deal_price = Column(Float, nullable=True)
    best_deal_reasoning = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    listing = relationship("Listing", back_populates="negotiations")
    conversations = relationship("Conversation", back_populates="negotiation")


class Conversation(Base):
    """Conversation thread for a specific listing in a negotiation"""
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id"), nullable=False)
    listing_id = Column(String, ForeignKey("listings.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    negotiation = relationship("Negotiation", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")


class Message(Base):
    """Individual message in a conversation thread"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    sender_type = Column(String, nullable=False)  # "agent", "seller", "system"
    content = Column(Text, nullable=False)
    offer_price = Column(Float, nullable=True)
    message_metadata = Column(JSON, nullable=True)  # For storing additional data like reasoning
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")


class Approval(Base):
    """User approval/rejection of a deal"""
    __tablename__ = "approvals"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id"), nullable=False)
    action = Column(String, nullable=False)  # "approved", "rejected"
    created_at = Column(DateTime, default=datetime.utcnow)


def get_db_engine(database_url: str):
    """Create database engine"""
    return create_engine(database_url, connect_args={"check_same_thread": False})


def get_session_maker(engine):
    """Create session maker"""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(database_url: str):
    """Initialize database tables"""
    try:
        engine = get_db_engine(database_url)
        Base.metadata.create_all(bind=engine)
        return engine
    except Exception as e:
        # Extract the actual file path from the URL for better error messages
        file_path = database_url.replace("sqlite:///", "")
        raise RuntimeError(
            f"Failed to initialize database at {file_path}. "
            f"Error: {str(e)}. "
            f"Please ensure the directory exists and is writable."
        ) from e
