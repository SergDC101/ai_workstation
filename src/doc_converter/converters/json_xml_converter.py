import json
import xml.etree.ElementTree as ET
from typing import List
from src.converters.base import BaseConverter
from src.schemas import ContentItem


class JSONXMLConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[ContentItem]:
        content = file_content.decode('utf-8')

        if filename.endswith('.json'):
            return self._convert_json(content)
        else:  # XML
            return self._convert_xml(content)

    def _convert_json(self, content: str) -> List[ContentItem]:
        try:
            data = json.loads(content)

            # Конвертируем JSON в читаемый текст
            text_content = self._json_to_text(data)
            cleaned_text = self.clean_text(text_content)

            if self.split_mode == 'chunks':
                return self.split_by_chunks(cleaned_text, {"type": "json"})
            else:
                return [ContentItem(content=cleaned_text, metadata={"type": "json"})]

        except json.JSONDecodeError as e:
            return [ContentItem(content=f"Ошибка парсинга JSON: {str(e)}", metadata={"error": True})]

    def _convert_xml(self, content: str) -> List[ContentItem]:
        try:
            # Парсим XML
            root = ET.fromstring(content)

            # Конвертируем в текст
            text_content = self._xml_to_text(root)
            cleaned_text = self.clean_text(text_content)

            if self.split_mode == 'chunks':
                return self.split_by_chunks(cleaned_text, {"type": "xml"})
            else:
                return [ContentItem(content=cleaned_text, metadata={"type": "xml"})]

        except ET.ParseError as e:
            return [ContentItem(content=f"Ошибка парсинга XML: {str(e)}", metadata={"error": True})]

    def _json_to_text(self, data, prefix="") -> str:
        """Конвертирует JSON в текст"""
        if isinstance(data, dict):
            parts = []
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    nested = self._json_to_text(value, f"{prefix}{key}.")
                    if nested:
                        parts.append(nested)
                else:
                    parts.append(f"{prefix}{key}: {value}")
            return " ".join(parts)
        elif isinstance(data, list):
            parts = []
            for i, item in enumerate(data):
                nested = self._json_to_text(item, f"{prefix}{i}.")
                if nested:
                    parts.append(nested)
            return " ".join(parts)
        else:
            return str(data)

    def _xml_to_text(self, element, prefix="") -> str:
        """Конвертирует XML в текст"""
        parts = []

        # Добавляем тег
        tag_name = element.tag.split('}')[-1]  # Убираем namespace если есть
        parts.append(f"{prefix}{tag_name}")

        # Добавляем атрибуты
        if element.attrib:
            attrs = ", ".join(f"{k}: {v}" for k, v in element.attrib.items())
            parts.append(f"(атрибуты: {attrs})")

        # Добавляем текст
        if element.text and element.text.strip():
            parts.append(f": {element.text.strip()}")

        # Добавляем дочерние элементы
        for child in element:
            child_text = self._xml_to_text(child, prefix + "  ")
            if child_text:
                parts.append(child_text)

        return " ".join(parts)