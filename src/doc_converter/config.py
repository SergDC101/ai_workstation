from src.converters.csv_converter import CSVConverter
from src.converters.docx_converter import DOCXConverter
from src.converters.excel_converter import ExcelConverter
from src.converters.html_converter import HTMLConverter
from src.converters.json_xml_converter import JSONXMLConverter
from src.converters.pdf_converter import PDFConverter
from src.converters.powerpoint_converter import PowerPointConverter
from src.converters.text_converter import TextConverter

MIME_CONVERTERS = {
    # PDF
    'application/pdf': PDFConverter,
    # Word
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': DOCXConverter,
    'application/msword': DOCXConverter,
    # Excel
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ExcelConverter,
    'application/vnd.ms-excel': ExcelConverter,
    # PowerPoint
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': PowerPointConverter,
    'application/vnd.ms-powerpoint': PowerPointConverter,
    # Текстовые форматы
    'text/plain': TextConverter,
    'text/html': HTMLConverter,
    'text/csv': CSVConverter,
    # JSON/XML
    'application/json': JSONXMLConverter,
    'application/xml': JSONXMLConverter,
    'text/xml': JSONXMLConverter,
}

# Расширения файлов
EXTENSION_CONVERTERS = {
    '.pdf': PDFConverter,
    '.docx': DOCXConverter,
    '.doc': DOCXConverter,
    '.txt': TextConverter,
    '.md': TextConverter,
    '.html': HTMLConverter,
    '.htm': HTMLConverter,
    '.xlsx': ExcelConverter,
    '.xls': ExcelConverter,
    '.pptx': PowerPointConverter,
    '.ppt': PowerPointConverter,
    '.csv': CSVConverter,
    '.json': JSONXMLConverter,
    '.xml': JSONXMLConverter,
}