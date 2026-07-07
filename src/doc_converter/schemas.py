from enum import Enum
from typing import List, Optional, Any
from pydantic import BaseModel, Field

class SplitMode(str, Enum):
    NONE = "none"
    PAGE = "page"
    HEADERS = "headers"
    CHUNKS = "chunks"

class ConversionRequest(BaseModel):
    split_mode: SplitMode = Field(default=SplitMode.NONE, description="Режим разбиения текста")
    chunk_size: Optional[int] = Field(default=1000, description="Размер чанка в символах (для режима chunks)")
    chunk_overlap: Optional[int] = Field(default=200, description="Перекрытие между чанками (для режима chunks)")

class ContentItem(BaseModel):
    content: str = Field(..., description="Содержимое в формате Markdown (очищенное от \\n)")
    # metadata: dict[str, Any] = Field(default_factory=dict, description="Метаданные части документа")

class ConversionResponse(BaseModel):
    content_preview: List[ContentItem] = Field(..., description="Массив с частями документа")
    total_parts: int = Field(..., description="Общее количество частей")
    original_filename: str = Field(..., description="Имя исходного файла")
    split_mode: SplitMode = Field(..., description="Примененный режим разбиения")