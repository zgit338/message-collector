from enum import Enum


class FieldType(str, Enum):
    TITLE = "title"
    AUTHOR = "author"
    DATE = "date"
    SOURCE = "source"
    CONTENT = "content"


class ExportFormat(str, Enum):
    OBSIDIAN_MD = "obsidian_markdown"
