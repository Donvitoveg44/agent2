from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, LargeBinary, Text
from sqlmodel import Field, SQLModel


class GeneratedImage(SQLModel, table=True):
    __tablename__ = "generated_images"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    prompt: str = Field(sa_column=Column(Text, nullable=False))
    media_type: str = Field(max_length=50, nullable=False)
    data: bytes = Field(sa_column=Column(LargeBinary, nullable=False))
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
