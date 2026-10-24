from uuid import UUID

from app.repositories.reports import ReportRepository


class ReportNotFoundError(LookupError):
    pass


class ReportValidationError(ValueError):
    pass


class ReportService:
    def __init__(self, repository: ReportRepository):
        self.repository = repository

    def create_report(
        self,
        reporter_id: str,
        booking_id: UUID | None,
        charger_id: UUID | None,
        reason: str,
    ) -> dict:
        if (booking_id is None) == (charger_id is None):
            raise ReportValidationError("Exactly one subject is required")
        if booking_id is not None and charger_id is not None:
            booking_charger = self.repository.booking_charger(booking_id)
            if booking_charger is None:
                raise ReportNotFoundError("Report subject not found")
            if booking_charger != charger_id:
                raise ReportValidationError(
                    "charger_id must match the booking's charger"
                )
        report = self.repository.create_report(
            reporter_id, booking_id, charger_id, reason
        )
        if report is None:
            raise ReportNotFoundError("Report subject not found")
        return report

    def list_reports(self, reporter_id: str) -> list[dict]:
        return self.repository.list_for_reporter(reporter_id)
