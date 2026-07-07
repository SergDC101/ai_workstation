import io
import pdfplumber
from typing import List
from src.doc_converter.converters.base import BaseConverter
from src.doc_converter.schemas import SplitMode


class PDFConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[str]:
        items = []

        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            if self.split_mode == SplitMode.PAGE:
                # Разбиение по страницам
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text() or ""
                    # Очищаем текст от \n
                    cleaned_text = self.clean_text(text)

                    items.append(cleaned_text)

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
                items = [cleaned_text]

        return items