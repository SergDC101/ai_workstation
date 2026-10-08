import os

from fastapi import APIRouter, HTTPException, UploadFile, Query, Form
from fastapi.params import File, Depends
from fastapi.responses import JSONResponse
from typing import Optional

from src.auth.base_config import current_user
from src.auth.models import User
from src.doc_converter.config import EXTENSION_CONVERTERS

from src.doc_converter.schemas import SplitMode, ConversionRequest, ConversionResponse

from src.doc_converter.manager import file_split

router = APIRouter(prefix="/documents", tags=["Edit Document"])


@router.post("/check_split/")
async def check_file_split(
        file: UploadFile = File(..., description="Файл для конвертации"),
        split_mode: SplitMode = Form(SplitMode.NONE, description="Режим разбиения текста"),
        chunk_size: int = Form(1000, description="Размер чанка в символах (для режима chunks)", ge=100, le=10000),
        chunk_overlap: int = Form(200, description="Перекрытие между чанками (для режима chunks)", ge=0, le=1000),
        user_info: User = Depends(current_user),
):
    return await file_split(file, split_mode, chunk_size, chunk_overlap)
