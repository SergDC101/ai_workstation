import uuid
from datetime import datetime

from sqlalchemy import (
    Table, MetaData, Column, Integer, String,
    ForeignKey, UniqueConstraint, CheckConstraint, UUID, DateTime
)

from src.database import metadata

provider = Table(
    'provider', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(100), nullable=False, unique=True),
)

model = Table(
    'model', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(100), nullable=False, unique=True),
)

provider_model = Table(
    'provider_model', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('provider_id', UUID(as_uuid=True), ForeignKey('provider.uuid', ondelete='CASCADE'), nullable=False),
    Column('model_id', UUID(as_uuid=True), ForeignKey('model.uuid', ondelete='CASCADE'), nullable=False),
    Column('model_type', String(20), CheckConstraint("model_type IN ('chat', 'embedding')", name='ck_model_type'), nullable=False),
    UniqueConstraint('provider_id', 'model_id', 'model_type', name='uq_provider_model_type'),
    UniqueConstraint('provider_id', 'id', name='uq_provider_model_provider_id'),
)

mcp_server = Table(
    'mcp_server', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(100), nullable=False, unique=True, index=True),
    Column('url', String(500), nullable=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    Column('date_update', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
)


mcp_server_agent = Table(
    'mcp_server_agent', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('mcp_server_uuid', UUID(as_uuid=True), ForeignKey('mcp_server.uuid', ondelete='CASCADE'), nullable=False),
    Column('agent_uuid', UUID(as_uuid=True), ForeignKey('agent.uuid', ondelete='CASCADE'), nullable=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    UniqueConstraint('mcp_server_uuid', 'agent_uuid', name='uq_mcp_server_agent'),
)