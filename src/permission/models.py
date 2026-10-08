import uuid
from datetime import datetime
from sqlalchemy import (
    Table, MetaData, Column, String,
    ForeignKey, DateTime, UUID, Integer, UniqueConstraint, Boolean
)

from src.database import metadata

permission = Table(
    'permission', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(255), nullable=False, index=True),
    Column('agent_id', UUID(as_uuid=True), ForeignKey('agent.uuid', ondelete='CASCADE'), nullable=False),
    Column('client_id', UUID(as_uuid=True), ForeignKey('client.uuid', ondelete='CASCADE'), nullable=True),
    Column('external_token', String(255), nullable=False, unique=True, index=True),
    Column('chatwoot_flag', Boolean, nullable=True, default=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    Column('date_update', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
)

source_agent = Table(
    'source_agent', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('source_id', UUID(as_uuid=True), ForeignKey('source.uuid', ondelete='CASCADE'), nullable=False),
    Column('agent_id', UUID(as_uuid=True), ForeignKey('agent.uuid', ondelete='CASCADE'), nullable=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    UniqueConstraint('source_id', 'agent_id', name='uq_source_agent'),
)