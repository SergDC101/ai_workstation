import pandas as pd
import io
from typing import List
from src.converters.base import BaseConverter
from src.schemas import ContentItem


class ExcelConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[ContentItem]:
        items = []

        # Определяем движок для чтения
        if filename.endswith('.xlsx'):
            engine = 'openpyxl'
        else:
            engine = 'xlrd'

        # Читаем все листы
        excel_file = pd.ExcelFile(io.BytesIO(file_content), engine=engine)

        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(io.BytesIO(file_content), sheet_name=sheet_name, engine=engine)

            # Конвертируем DataFrame в текст
            if not df.empty:
                text_content = self._df_to_text(df)
                cleaned_text = self.clean_text(text_content)

                # Добавляем информацию о листе
                full_content = f"Лист: {sheet_name}. {cleaned_text}"

                items.append(ContentItem(
                    content=full_content,
                    metadata={"sheet": sheet_name, "rows": len(df), "columns": len(df.columns)}
                ))

        # Объединяем если нужно
        if self.split_mode.value in ['none', 'chunks']:
            combined_content = ". ".join([item.content for item in items])
            cleaned_combined = self.clean_text(combined_content)

            if self.split_mode == 'chunks':
                return self.split_by_chunks(cleaned_combined, {"sheets": len(items)})
            else:
                return [ContentItem(content=cleaned_combined, metadata={"sheets": len(items)})]

        return items

    def _df_to_text(self, df: pd.DataFrame) -> str:
        """Конвертирует DataFrame в текст"""
        # Заменяем NaN на пустые строки
        df = df.fillna('')

        text_parts = []

        # Добавляем заголовки колонок
        headers = "Колонки: " + ", ".join(str(col) for col in df.columns)
        text_parts.append(headers)

        # Добавляем данные (первые 50 строк)
        for idx, row in df.head(50).iterrows():
            row_text = "Строка {}: ".format(idx + 1) + ", ".join(str(val) for val in row)
            text_parts.append(row_text)

        if len(df) > 50:
            text_parts.append(f"И еще {len(df) - 50} строк")

        return " ".join(text_parts)