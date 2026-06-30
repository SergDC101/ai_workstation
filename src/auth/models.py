from datetime import datetime
from sqlalchemy import (
    Table, MetaData, Column, Integer, String, DateTime, func
)

metadata = MetaData()

user = Table(
    'users', metadata,
    Column('id', Integer, primary_key=True, index=True),
    Column('username', String(50), unique=True, nullable=False, index=True),
    Column('hashed_password', String(255), nullable=False),
    Column('created_at', DateTime(timezone=True), server_default=func.now()),
    Column('updated_at', DateTime(timezone=True), onupdate=datetime.utcnow),
)