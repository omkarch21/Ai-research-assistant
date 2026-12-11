from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class Paper(Base):
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    title = Column(String(500), nullable=False, index=True)
    authors = Column(Text, nullable=True, default="")
    abstract = Column(Text, nullable=True, default="")
    keywords = Column(Text, nullable=True, default="")
    publication_year = Column(Integer, nullable=True, index=True)
    journal = Column(String(255), nullable=True, index=True)
    conference = Column(String(255), nullable=True)
    doi = Column(String(255), nullable=True, index=True)
    
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    page_count = Column(Integer, nullable=False, default=0)

    # Phase 3: Intelligent PDF engine output (Structured JSON)
    structured_content = Column(Text, nullable=True, default="")

    # Phase 4: OpenAI AI Analysis Engine output (17 Structured JSON fields)
    ai_analysis = Column(Text, nullable=True, default="")

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", backref="papers")
