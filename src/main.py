from dotenv import load_dotenv
from fastapi import FastAPI
import uvicorn
from src.auth.router import router as auth_router
from src.provider.router import router as provider_router
from src.source.router import router as source_router
from src.agent.router import router as agent_router

app = FastAPI()

load_dotenv()

all_routers = [
    auth_router,
    provider_router,
    source_router,
    agent_router
]

for router in all_routers:
    app.include_router(router)

if __name__ == '__main__':
    uvicorn.run("main:app", host="0.0.0.0", port=8064, reload=True)
