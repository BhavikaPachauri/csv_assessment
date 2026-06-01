from http import HTTPStatus


class AppError(Exception):
    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, detail: str | None = None):
        self.message = message
        self.detail = detail
        super().__init__(message)

    def to_dict(self) -> dict:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "detail": self.detail,
        }


class NotFoundError(AppError):
    status_code = 404
    error_code = "NOT_FOUND"


class ValidationError(AppError):
    status_code = 422
    error_code = "VALIDATION_ERROR"


class UnsupportedFileTypeError(AppError):
    status_code = 415
    error_code = "UNSUPPORTED_FILE_TYPE"


class FileTooLargeError(AppError):
    status_code = 413
    error_code = "FILE_TOO_LARGE"


class ExtractionError(AppError):
    status_code = 500
    error_code = "EXTRACTION_FAILED"


class OCRError(AppError):
    status_code = 500
    error_code = "OCR_FAILED"


class AIParsingError(AppError):
    status_code = 500
    error_code = "AI_PARSING_FAILED"


class MappingError(AppError):
    status_code = 500
    error_code = "MAPPING_FAILED"


class PipelineError(AppError):
    status_code = 500
    error_code = "PIPELINE_FAILED"

    def __init__(self, message: str, stage: str, detail: str | None = None):
        self.stage = stage
        super().__init__(message, detail)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["stage"] = self.stage
        return d
