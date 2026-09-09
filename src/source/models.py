import uuid
from datetime import datetime
from sqlalchemy import (
    Table, MetaData, Column, Integer, String, Float, Text,
    ForeignKey, DateTime, UniqueConstraint, CheckConstraint, UUID, ForeignKeyConstraint, JSON
)
from src.database import metadata

source = Table(
    'source', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(100), nullable=False),
    Column('provider_id', UUID(as_uuid=True), ForeignKey('provider.uuid', ondelete='RESTRICT'), nullable=False),
    Column('provider_model_id', Integer, ForeignKey('provider_model.id', ondelete='RESTRICT'), nullable=False),
    # Составной внешний ключ для гарантии соответствия provider_id в provider_model
    ForeignKeyConstraint(
        ['provider_id', 'provider_model_id'],
        ['provider_model.provider_id', 'provider_model.id'],
        name='fk_source_provider_model_consistency',
    ),
)


document = Table(
    'document', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column('name', String(255), nullable=False),
    Column('text', Text, nullable=False),
    Column('split_type', String(20), CheckConstraint("model_type IN ('none', 'page', 'headers', 'chunks')", name='ck_model_type'), nullable=False),
    Column('chunk_size', Integer, nullable=False),
    Column('chunk_overlap', Integer, nullable=False),
    Column('source_id', UUID(as_uuid=True), ForeignKey('source.uuid', ondelete='CASCADE'), nullable=True),
    Column('date_create', DateTime, default=datetime.utcnow),
    Column('date_update', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
    Column('group_id', UUID(as_uuid=True), nullable=True),
    Column('page', Integer, nullable=True),
    Column('total_pages', Integer, nullable=True),
    Column('qdrant_uuid', UUID(as_uuid=True), nullable=True)
)

