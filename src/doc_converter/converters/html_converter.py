from bs4 import BeautifulSoup
from typing import List
from src.doc_converter.converters.base import BaseConverter



class HTMLConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[str]:
        html_content = file_content.decode('utf-8')

        # Парсим HTML
        soup = BeautifulSoup(html_content, 'html.parser')

        # Удаляем скрипты и стили
        for script in soup(["script", "style"]):
            script.decompose()

        # Получаем текст
        text_content = soup.get_text(separator=' ')

        # Очищаем текст
        cleaned_text = self.clean_text(text_content)

        # Извлекаем заголовок
        title = soup.title.string if soup.title else filename

        full_content = f"{title}. {cleaned_text}"

        if self.split_mode == 'headers':
            return self._split_by_headers(full_content)
        elif self.split_mode == 'chunks':
            return self.split_by_chunks(full_content, {"title": title})
        else:
            return [full_content]

    def _split_by_headers(self, content: str) -> List[str]:
        """Разбивает текст по заголовкам (поиск маркеров заголовков)"""
        sentences = content.split('. ')
        items = []
        current_section = []

        for sentence in sentences:
            if any(sentence.strip().startswith(h) for h in ['#', 'Заголовок', 'Title']):
                if current_section:
                    items.append(". ".join(current_section))
                current_section = [sentence]
            else:
                current_section.append(sentence)

        if current_section:
            items.append(". ".join(current_section))

        return items