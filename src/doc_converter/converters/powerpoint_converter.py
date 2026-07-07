from pptx import Presentation
import io
from typing import List
from src.doc_converter.converters.base import BaseConverter


class PowerPointConverter(BaseConverter):
    async def convert(self, file_content: bytes, filename: str) -> List[str]:
        prs = Presentation(io.BytesIO(file_content))
        items = []

        for slide_num, slide in enumerate(prs.slides, 1):
            slide_texts = []

            # Заголовок слайда
            if slide.shapes.title and slide.shapes.title.text:
                slide_texts.append(f"Заголовок: {slide.shapes.title.text}")

            # Текст из других форм
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text and shape != slide.shapes.title:
                    slide_texts.append(shape.text)

            if slide_texts:
                full_content = self.clean_text(" ".join(slide_texts))

                items.append(full_content)

        # Объединяем если нужно
        if self.split_mode.value in ['none', 'chunks']:
            combined_content = ". ".join([item.content for item in items])
            cleaned_combined = self.clean_text(combined_content)

            if self.split_mode == 'chunks':
                return self.split_by_chunks(cleaned_combined, {"total_slides": len(prs.slides)})
            else:
                return [cleaned_combined]

        return items