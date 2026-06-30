from sqlalchemy import (
    Table, MetaData, Column, Integer, String, Float, Text,
    ForeignKey, UUID
)

metadata = MetaData()

agent = Table(
    'agent', metadata,
    Column('uuid', UUID(as_uuid=True), primary_key=True),
    Column('name', String(100), nullable=False),
    Column('provider_id', UUID(as_uuid=True), ForeignKey('provider.uuid', ondelete='RESTRICT'), nullable=False),
    Column('provider_model_id', Integer, ForeignKey('provider_model.id', ondelete='RESTRICT'), nullable=False),
    Column('system_prompt', Text),
    Column('max_tokens', Integer),
    Column('temperature', Float),
    # Составной внешний ключ для гарантии соответствия provider_id в provider_model
    ForeignKey(
        ['provider_id', 'provider_model_id'],
        ['provider_model.provider_id', 'provider_model.id'],
        name='fk_agent_provider_model_consistency'
    ),
)