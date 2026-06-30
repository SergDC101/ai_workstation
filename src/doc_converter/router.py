import os

from fastapi import APIRouter, HTTPException, UploadFile, Query, Form
from fastapi.params import File
from fastapi.responses import JSONResponse
from typing import Optional

from src.config import EXTENSION_CONVERTERS

from src.schemas import SplitMode, ConversionRequest, ConversionResponse

router = APIRouter(prefix="/documents", tags=["document"])


@router.post("/check_split/")
async def check_file_split(
        file: UploadFile = File(..., description="Файл для конвертации"),
        split_mode: SplitMode = Form(SplitMode.NONE, description="Режим разбиения текста"),
        chunk_size: int = Form(1000, description="Размер чанка в символах (для режима chunks)", ge=100, le=10000),
        chunk_overlap: int = Form(200, description="Перекрытие между чанками (для режима chunks)", ge=0, le=1000),
):
    """
    Конвертирует документ в формат Markdown с возможностью разбиения на части
    """
    try:
        # Читаем файл
        file_content = await file.read()

        # Определяем тип файла
        file_extension = os.path.splitext(file.filename)[1].lower()
        converter_class = EXTENSION_CONVERTERS.get(file_extension)

        if not converter_class:
            raise HTTPException(
                status_code=400,
                detail=f"Неподдерживаемый формат файла: {file_extension}"
            )

        # Создаем запрос
        request = ConversionRequest(
            split_mode=split_mode,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        # Создаем конвертер
        converter = converter_class(request)

        # Конвертируем
        items = await converter.convert(file_content, file.filename)

        # Формируем ответ
        response = ConversionResponse(
            content_preview=items,
            total_parts=len(items),
            original_filename=file.filename,
            split_mode=split_mode
        )

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка конвертации: {str(e)}")
    finally:
        await file.close()
