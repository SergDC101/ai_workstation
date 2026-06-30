from docx import Document
import io
from typing import List
from src.converters.base import BaseConverter
from src.schemas import ContentItem, SplitMode


class DOCXConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[ContentItem]:
        doc = Document(io.BytesIO(file_content))

        if self.split_mode == SplitMode.HEADERS:
            return self._split_by_headers(doc)
        else:
            full_text = self._extract_all_text(doc)
            cleaned_text = self.clean_text(full_text)

            if self.split_mode == SplitMode.CHUNKS:
                return self.split_by_chunks(cleaned_text)
            else:
                return [ContentItem(content=cleaned_text)]

    def _extract_all_text(self, doc) -> str:
        """Извлекает весь текст из документа"""
        paragraphs = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                paragraphs.append(paragraph.text)

        return " ".join(paragraphs)

    def _split_by_headers(self, doc) -> List[ContentItem]:
        """Разбивает документ по заголовкам"""
        items = []
        current_section = []
        current_heading = None
        current_level = None

        for paragraph in doc.paragraphs:
            if paragraph.style.name.startswith('Heading'):
                # Сохраняем предыдущую секцию
                if current_section:
                    section_text = self.clean_text(" ".join(current_section))
                    items.append(ContentItem(
                        content=section_text,
                        metadata={"heading": current_heading, "level": current_level}
                    ))

                # Начинаем новую секцию
                current_heading = paragraph.text
                current_level = int(paragraph.style.name.replace('Heading', ''))
                current_section = [paragraph.text]
            else:
                if paragraph.text.strip():
                    current_section.append(paragraph.text)

        # Добавляем последнюю секцию
        if current_section:
            section_text = self.clean_text(" ".join(current_section))
            items.append(ContentItem(
                content=section_text,
                metadata={"heading": current_heading, "level": current_level}
            ))

        return items