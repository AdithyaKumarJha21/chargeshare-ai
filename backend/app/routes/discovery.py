from typing import Annotated

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.matching.filters import filter_candidates
from app.matching.models import SearchRequest
from app.matching.ranking import rank
from app.repositories.discovery import DiscoveryRepository
from app.schemas.chargers import ChargerPublicRead

router = APIRouter(prefix="/chargers", tags=["discovery"])


def get_discovery_repository(
    connection=Depends(get_db_connection),
) -> DiscoveryRepository:
    return DiscoveryRepository(connection)

def require_driver(
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: DiscoveryRepository = Depends(get_discovery_repository),
) -> tuple[AuthenticatedUser, DiscoveryRepository]:
    if not repository.is_driver(current_user.user_id):
        raise HTTPException(status_code=403, detail="Driver role is required")
    return current_user, repository


def get_search_request(
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(default=5),
    connector_type: Literal["type1", "type2", "ccs2", "chademo"] | None = None,
    min_power_kw: float | None = None,
    max_price: float | None = None,
    start_time: datetime = Query(...),
    end_time: datetime = Query(...),
) -> SearchRequest:
    """Build the search model and expose cross-field validation as HTTP 422."""
    try:
        return SearchRequest(
            lat=lat,
            lng=lng,
            radius_km=radius_km,
            connector_type=connector_type,
            min_power_kw=min_power_kw,
            max_price=max_price,
            start_time=start_time,
            end_time=end_time,
        )
    except ValidationError as error:
        raise RequestValidationError(error.errors()) from error


@router.get("/nearby")
def nearby_chargers(
    context: Annotated[
        tuple[AuthenticatedUser, DiscoveryRepository], Depends(require_driver)
    ],
    request: Annotated[SearchRequest, Depends(get_search_request)],
    include_excluded: bool = False,
) -> dict:
    _, repository = context
    eligible, excluded = filter_candidates(repository.search(request), request)
    results = [
        {
            "charger": {
                "id": item.candidate.id,
                "title": item.candidate.title,
                "description": item.candidate.description,
                "public_latitude": item.candidate.public_latitude,
                "public_longitude": item.candidate.public_longitude,
                "connector_type": item.candidate.connector_type,
                "power_kw": item.candidate.power_kw,
                "price_per_hour": item.candidate.price_per_hour,
                "currency": item.candidate.currency,
                "verification_status": item.candidate.verification_status,
                "status": item.candidate.status,
            },
            "distance_km": item.distance_km,
            "score": item.score,
            "components": {
                "distance": item.components.distance,
                "availability": item.components.availability,
                "price": item.components.price,
                "power": item.components.power,
            },
            "reasons": item.reasons,
        }
        for item in rank(eligible, request)
    ]
    response: dict = {"results": results, "excluded_count": len(excluded)}
    if include_excluded:
        response["excluded"] = [
            {"charger_id": item.candidate.id, "reasons": item.reasons} for item in excluded
        ]
    return response


@router.get("/{charger_id}", response_model=ChargerPublicRead)
def get_public_charger(
    charger_id: UUID,
    context: Annotated[
        tuple[AuthenticatedUser, DiscoveryRepository], Depends(require_driver)
    ],
) -> dict:
    _, repository = context
    charger = repository.get_public(charger_id)
    if charger is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Charger not found")
    return charger
