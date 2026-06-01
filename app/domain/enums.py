from enum import Enum


class QuestionType(str, Enum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    TEXT = "text"
    LONG_TEXT = "long_text"
    NUMBER = "number"
    DATE = "date"
    RATING = "rating"
    YES_NO = "yes_no"
    SCALE = "scale"
    MATRIX = "matrix"
    FILE_UPLOAD = "file_upload"
    INFO = "info"
    DROPDOWN = "dropdown"


class SurveyOrReporting(str, Enum):
    SURVEY = "survey"
    REPORTING = "reporting"


class JobStatus(str, Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    PARSING = "parsing"
    MAPPING = "mapping"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
