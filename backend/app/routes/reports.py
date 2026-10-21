from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.reports import ReportRepository
from app.schemas.reports import ReportCreate, ReportRead
from app.services.reports import (
    ReportNotFoundError,
    ReportService,
    ReportValidationError,
)

router = APIRouter(prefix="/reports", tags=["reports"])


def get_report_repository(connection=Depends(get_db_connection)) -> ReportRepository:
    return ReportRepository(connection)


def get_report_service(
    repository: ReportRepository = Depends(get_report_repository),
) -> ReportService:
    return ReportService(repository)


ReportServiceDependency = Annotated[ReportService, Depends(get_report_service)]


@router.post("", response_model=ReportRead, status_code=201)
def create_report(
    payload: ReportCreate,
    service: ReportServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.create_report(
            current_user.user_id,
            payload.booking_id,
            payload.charger_id,
            payload.reason,
        )
    except ReportNotFoundError as error:
        raise HTTPException(status_code=404, detail="Report subject not found") from error
    except ReportValidationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/mine", response_model=list[ReportRead])
def list_my_reports(
    service: ReportServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[dict]:
    return service.list_reports(current_user.user_id)
