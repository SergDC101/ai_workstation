import io
import pdfplumber
from typing import List
from src.converters.base import BaseConverter
from src.schemas import ContentItem, SplitMode


class PDFConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[ContentItem]:
        items = []

        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            if self.split_mode == SplitMode.PAGE:
                # Разбиение по страницам
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text() or ""
                    # Очищаем текст от \n
                    cleaned_text = self.clean_text(text)

                    items.append(ContentItem(
                        content=cleaned_text,
                        metadata={"page": page_num, "total_pages": len(pdf.pages)}
                    ))

            elif self.split_mode == SplitMode.CHUNKS:
                # Собираем весь текст
                full_text = ""
                for page in pdf.pages:
                    text = page.extract_text() or ""
                    full_text += text + " "

                # Используем безопасное разбиение на чанки
                items = self.split_by_chunks(full_text, {"total_pages": len(pdf.pages)})

            else:
                # Объединяем все страницы
                full_text = ""
                for page in pdf.pages:
                    text = page.extract_text() or ""
                    full_text += text + " "

                cleaned_text = self.clean_text(full_text)
                items = [ContentItem(content=cleaned_text, metadata={"total_pages": len(pdf.pages)})]

        return items