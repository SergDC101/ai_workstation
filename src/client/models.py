import uuid
from datetime import datetime
from sqlalchemy import (
    Table, Column, String, DateTime, UUID, Boolean
)
from src.database import metadata


client = Table(
    'client', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(255),unique=True, nullable=False),
    Column('auth_token', UUID(as_uuid=True), nullable=False, unique=True, index=True, default=uuid.uuid4),
    Column('private', Boolean, nullable=True, default=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    Column('date_update', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
)