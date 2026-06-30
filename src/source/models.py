from datetime import datetime
from sqlalchemy import (
    Table, MetaData, Column, Integer, String, Float, Text,
    ForeignKey, DateTime, UniqueConstraint, CheckConstraint, UUID
)

metadata = MetaData()

source = Table(
    'source', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True),
    Column('name', String(100), nullable=False),
    Column('provider_id', UUID(as_uuid=True), ForeignKey('provider.uuid', ondelete='RESTRICT'), nullable=False),
    Column('provider_model_id', Integer, ForeignKey('provider_model.id', ondelete='RESTRICT'), nullable=False),
    # Составной внешний ключ для гарантии соответствия provider_id в provider_model
    ForeignKey(
        ['provider_id', 'provider_model_id'],
        ['provider_model.provider_id', 'provider_model.id'],
        name='fk_source_provider_model_consistency'
    ),
)


document = Table(
    'document', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True),
    Column('name', String(255), nullable=False),
    Column('source_id', UUID(as_uuid=True), ForeignKey('source.uuid', ondelete='CASCADE'), nullable=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    Column('date_update', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
)

source_permission = Table(
    'source_permission', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('source_id', UUID(as_uuid=True), ForeignKey('source.uuid', ondelete='CASCADE'), nullable=False),
    Column('permission_id', UUID(as_uuid=True), ForeignKey('permission.uuid', ondelete='CASCADE'), nullable=False),
    Column('date_create', DateTime, default=datetime.utcnow),
    UniqueConstraint('source_id', 'permission_id', name='uq_source_permission'),
)