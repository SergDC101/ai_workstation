from abc import ABC, abstractmethod
from typing import List, Optional
import re
from src.schemas import ContentItem, SplitMode, ConversionRequest


class BaseConverter(ABC):
    """Базовый класс для всех конвертеров документов"""

    def __init__(self, request: ConversionRequest):
        self.request = request
        self.split_mode = request.split_mode
        self.chunk_size = request.chunk_size
        self.chunk_overlap = request.chunk_overlap

    @abstractmethod
    async def convert(self, file_content: bytes, filename: str) -> List[ContentItem]:
        """Конвертирует файл в список частей Markdown"""
        pass

    def clean_text(self, text: str) -> str:
        """Очищает текст от лишних пробелов и переносов строк"""
        if not text:
            return ""

        # Заменяем множественные переносы строк и пробелы на один пробел
        text = re.sub(r'\n+', ' ', text)
        text = re.sub(r'\s+', ' ', text)

        # Убираем пробелы в начале и конце
        return text.strip()

    def split_by_chunks(self, text: str, metadata: Optional[dict] = None) -> List[ContentItem]:
        """Разбивает текст на чанки с защитой от бесконечного цикла"""
        if self.split_mode != SplitMode.CHUNKS or not text:
            return [ContentItem(content=text, metadata=metadata or {})]

        chunk_size = self.chunk_size
        overlap = self.chunk_overlap
        chunks = []

        start = 0
        text_length = len(text)
        chunk_index = 0
        max_iterations = (text_length // min(chunk_size, 1)) + 1000
        iteration = 0

        while start < text_length and iteration < max_iterations:
            iteration += 1

            end = min(start + chunk_size, text_length)

            # Если это не последний чанк, пытаемся найти хорошую границу
            if end < text_length:
                split_point = -1

                # Ищем конец предложения
                for pos in range(end - 1, start, -1):
                    if pos < text_length and text[pos] in ['.', '!', '?'] and pos + 1 < text_length and text[
                        pos + 1] == ' ':
                        split_point = pos + 1
                        break

                # Если не нашли предложение, ищем пробел
                if split_point == -1:
                    last_space = text.rfind(' ', start, end)
                    if last_space > start:
                        split_point = last_space + 1

                # Если нашли границу и она не слишком близко к началу
                if split_point != -1 and split_point > start:
                    if split_point - start > chunk_size // 4:
                        end = split_point

                # Защита от зацикливания
                if end <= start:
                    end = min(start + max(chunk_size // 10, 1), text_length)

            # Извлекаем и очищаем текст чанка
            chunk_text = self.clean_text(text[start:end])
            if chunk_text:
                chunk_metadata = {
                    **(metadata or {}),
                    "chunk_index": chunk_index,
                    "start_char": start,
                    "end_char": end
                }
                chunks.append(ContentItem(content=chunk_text, metadata=chunk_metadata))
                chunk_index += 1

            # Вычисляем следующую начальную позицию
            new_start = end - overlap if overlap > 0 and end < text_length else end
            if new_start <= start:
                new_start = start + max(chunk_size // 10, 1)

            start = min(new_start, text_length)

        return chunks

