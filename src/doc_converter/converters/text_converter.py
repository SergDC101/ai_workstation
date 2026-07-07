from typing import List
from src.doc_converter.converters.base import BaseConverter
from src.doc_converter.schemas import SplitMode


class TextConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[str]:
        # Пробуем разные кодировки
        encodings = ['utf-8', 'cp1251', 'latin-1']
        text = None

        for encoding in encodings:
            try:
                text = file_content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue

        if text is None:
            text = file_content.decode('latin-1')

        # Очищаем текст от \n
        cleaned_text = self.clean_text(text)

        if self.split_mode == SplitMode.HEADERS:
            return self._split_by_headers(cleaned_text)
        elif self.split_mode == SplitMode.CHUNKS:
            return self.split_by_chunks(cleaned_text)
        else:
            return [cleaned_text]

    def _split_by_headers(self, text: str) -> List[str]:
        """Разбиение по заголовкам для текстовых файлов"""
        # Простое разбиение по маркерам заголовков
        lines = text.split('. ')
        items = []
        current_section = []

        for line in lines:
            if line.strip().startswith('#'):
                if current_section:
                    items.append(". ".join(current_section))
                current_section = [line]
            else:
                current_section.append(line)

        if current_section:
            items.append(". ".join(current_section))

        return items