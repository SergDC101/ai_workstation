from datetime import datetime
from sqlalchemy import (
    Table, MetaData, Column,  String,
    ForeignKey, DateTime, UUID
)

metadata = MetaData()

permission = Table(
    'permission', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True),
    Column('agent_id', UUID(as_uuid=True), ForeignKey('agent.uuid', ondelete='CASCADE'), nullable=False),
    Column('external_token', String(255), nullable=False, unique=True, index=True),
    Column('date_create', DateTime, default=datetime.utcnow),
    Column('date_update', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
)