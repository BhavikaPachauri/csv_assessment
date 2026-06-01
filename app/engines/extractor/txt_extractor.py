from app.engines.extractor.base import ExtractedBlock, ExtractionResult


class TxtExtractor:
    def can_handle(self, mime_type: str, extension: str) -> bool:
        return mime_type in {"text/plain", "text/csv"} or extension.lower() in {".txt", ".text"}

    async def extract(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        text = file_bytes.decode("utf-8", errors="replace")
        blocks = [
            ExtractedBlock(text=line.strip(), kind="paragraph", page=1)
            for line in text.splitlines()
            if line.strip()
        ]
        return ExtractionResult(blocks=blocks, raw_text=text, page_count=1)
