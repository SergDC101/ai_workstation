import pandas as pd
import io
from typing import List
from src.converters.base import BaseConverter
from src.schemas import ContentItem


class CSVConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[ContentItem]:
        # Пробуем разные кодировки
        encodings = ['utf-8', 'cp1251', 'latin-1']
        df = None

        for encoding in encodings:
            try:
                df = pd.read_csv(io.BytesIO(file_content), encoding=encoding)
                break
            except UnicodeDecodeError:
                continue

        if df is None:
            df = pd.read_csv(io.BytesIO(file_content), encoding='latin-1')

        # Заменяем NaN на пустые строки
        df = df.fillna('')

        # Создаем текстовое представление
        text_parts = []
        text_parts.append(f"CSV файл: {filename}. Строк: {len(df)}, Колонок: {len(df.columns)}")
        text_parts.append("Колонки: " + ", ".join(str(col) for col in df.columns))

        # Первые 20 строк данных
        for idx, row in df.head(20).iterrows():
            row_text = "Строка {}: ".format(idx + 1) + ", ".join(str(val) for val in row)
            text_parts.append(row_text)

        if len(df) > 20:
            text_parts.append(f"И еще {len(df) - 20} строк")

        full_content = self.clean_text(" ".join(text_parts))

        if self.split_mode == 'chunks':
            return self.split_by_chunks(full_content, {"rows": len(df), "columns": len(df.columns)})
        else:
            return [ContentItem(content=full_content, metadata={"rows": len(df), "columns": len(df.columns)})]