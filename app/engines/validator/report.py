from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.enums import ValidationSeverity


@dataclass
class ValidationIssue:
    severity: ValidationSeverity
    code: str
    message: str
    row: int | None = None
    column: str | None = None
    question_uuid: str | None = None


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)

    def add(
        self,
        severity: ValidationSeverity,
        code: str,
        message: str,
        row: int | None = None,
        column: str | None = None,
        question_uuid: str | None = None,
    ) -> None:
        self.issues.append(ValidationIssue(
            severity=severity,
            code=code,
            message=message,
            row=row,
            column=column,
            question_uuid=question_uuid,
        ))

    @property
    def has_errors(self) -> bool:
        return any(i.severity == ValidationSeverity.ERROR for i in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == ValidationSeverity.ERROR]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == ValidationSeverity.WARNING]

    def to_dict(self) -> dict:
        return {
            "has_errors": self.has_errors,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [
                {
                    "severity": i.severity.value,
                    "code": i.code,
                    "message": i.message,
                    "row": i.row,
                    "column": i.column,
                    "question_uuid": i.question_uuid,
                }
                for i in self.issues
            ],
        }
