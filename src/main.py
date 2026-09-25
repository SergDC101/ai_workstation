import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
import uvicorn
from starlette.middleware.cors import CORSMiddleware

from src.api.rabbitmq import RabbitMQManager
from src.auth.router import router as auth_router
from src.config import QueueName
from src.provider.router import router as provider_router
from src.source.router import router as source_router
from src.agent.router import router as agent_router
from src.permission.router import router as permission_router
from src.tasks.handlers import lifespan
from src.tasks.router import router as task_router
from src.doc_converter.router import router as document_router




app = FastAPI(lifespan=lifespan)

load_dotenv()

all_routers = [
    auth_router,
    provider_router,
    source_router,
    agent_router,
    permission_router,
    task_router,
    document_router
]

for router in all_routers:
    app.include_router(router)

origins = [
    "http://localhost:5173",
    "http://192.168.0.172:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS", "DELETE", "PATCH", "PUT"],
    allow_headers=["Content-Type", "Set-Cookie", "Access-Control-Allow-Headers", "Access-Control-Allow-Origin",
                   "Authorization"],
)

if __name__ == '__main__':
    uvicorn.run("main:app", host="0.0.0.0", port=8064, reload=True)
