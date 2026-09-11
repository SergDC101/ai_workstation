from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.tasks.manager import process_client_question
from src.tasks.schemas import GenerateAnswerRequest
from src.database import get_async_session

router = APIRouter(prefix="/generate", tags=["Tasks"])

@router.post("/answer")
async def generate_answer(
        request: GenerateAnswerRequest,
        session: AsyncSession = Depends(get_async_session),
):
    return await process_client_question(external_token=request.external_token,
                                         question=request.question,
                                         session=session,
                                         data=request.data,
                                         history=request.history)