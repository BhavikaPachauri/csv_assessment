from dataclasses import dataclass, field
from typing import Literal, Protocol, runtime_checkable


BlockKind = Literal["paragraph", "heading", "table_cell", "table_row", "list_item", "unknown"]


@dataclass
class ExtractedBlock:
    """
    One logical block of text from a document.
    Preserves structural metadata so downstream engines can use layout cues.
    """

    text: str
    kind: BlockKind = "paragraph"
    page: int = 0
    row: int | None = None      # table row index
    col: int | None = None      # table column index
    level: int | None = None    # heading level (1–6)
    bbox: tuple[float, float, float, float] | None = None  # (x0, y0, x1, y1)

    def is_empty(self) -> bool:
        return not self.text.strip()


@dataclass
class ExtractionResult:
    blocks: list[ExtractedBlock] = field(default_factory=list)
    raw_text: str = ""
    page_count: int = 0
    warnings: list[str] = field(default_factory=list)
    used_ocr: bool = False

    def text_by_page(self, page: int) -> str:
        return "\n".join(b.text for b in self.blocks if b.page == page and not b.is_empty())

    @property
    def full_text(self) -> str:
        if self.raw_text:
            return self.raw_text
        return "\n".join(b.text for b in self.blocks if not b.is_empty())


@runtime_checkable
class DocumentExtractor(Protocol):
    def can_handle(self, mime_type: str, extension: str) -> bool:
        ...

    async def extract(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        ...
