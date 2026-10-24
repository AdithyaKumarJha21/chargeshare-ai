from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.repositories.reports import ReportRepository
from app.repositories.reviews import ReviewConflictError, ReviewRepository
from app.routes.reports import get_report_repository
from app.routes.reviews import get_review_repository
from app.services.reports import ReportService, ReportValidationError


DRIVER = str(uuid4())
OTHER_DRIVER = str(uuid4())
BOOKING_ID = uuid4()
CHARGER_ID = uuid4()
OTHER_CHARGER_ID = uuid4()


def review_row():
    return {
        "id": uuid4(),
        "booking_id": BOOKING_ID,
        "reviewer_id": UUID(DRIVER),
        "rating": 5,
        "comment": "Great",
        "created_at": datetime.now(timezone.utc),
    }


class FakeReviewRepository:
    def __init__(self):
        self.status = "completed"
        self.review = None

    def create_review(self, driver_id, booking_id, rating, comment):
        if self.review is not None:
            raise ReviewConflictError("A review already exists for this booking")
        if driver_id != DRIVER or booking_id != BOOKING_ID or self.status != "completed":
            return None
        self.review = review_row()
        return self.review

    def booking_status_for_driver(self, driver_id, booking_id):
        if driver_id != DRIVER or booking_id != BOOKING_ID:
            return None
        return self.status


class FakeReportRepository:
    def __init__(self):
        self.reports = []

    def booking_charger(self, booking_id):
        return CHARGER_ID if booking_id == BOOKING_ID else None

    def create_report(self, reporter_id, booking_id, charger_id, reason):
        if booking_id == BOOKING_ID and reporter_id != DRIVER:
            return None
        if booking_id is None and charger_id != CHARGER_ID:
            return None
        report = {
            "id": uuid4(),
            "reporter_id": UUID(reporter_id),
            "charger_id": charger_id,
            "booking_id": booking_id,
            "reason": reason,
            "status": "open",
            "created_at": datetime.now(timezone.utc),
        }
        self.reports.append(report)
        return report

    def list_for_reporter(self, reporter_id):
        return [item for item in self.reports if str(item["reporter_id"]) == reporter_id]


@pytest.fixture
def client():
    review_repository = FakeReviewRepository()
    report_repository = FakeReportRepository()
    user = {"id": DRIVER}
    app.dependency_overrides[get_review_repository] = lambda: review_repository
    app.dependency_overrides[get_report_repository] = lambda: report_repository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=user["id"], claims={"sub": user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, user, review_repository, report_repository
    app.dependency_overrides.clear()


def test_unauthenticated_review_returns_401():
    app.dependency_overrides[get_review_repository] = lambda: FakeReviewRepository()
    with TestClient(app) as client:
        response = client.post(f"/bookings/{BOOKING_ID}/review", json={"rating": 5})
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_non_completed_review_returns_409(client):
    test_client, _, reviews, _ = client
    reviews.status = "pending"
    response = test_client.post(f"/bookings/{BOOKING_ID}/review", json={"rating": 5})
    assert response.status_code == 409


def test_review_by_non_driver_returns_404(client):
    test_client, user, _, _ = client
    user["id"] = OTHER_DRIVER
    response = test_client.post(f"/bookings/{BOOKING_ID}/review", json={"rating": 5})
    assert response.status_code == 404


def test_duplicate_review_returns_409(client):
    test_client, _, reviews, _ = client
    reviews.review = review_row()
    response = test_client.post(f"/bookings/{BOOKING_ID}/review", json={"rating": 5})
    assert response.status_code == 409


@pytest.mark.parametrize("rating", [0, 6])
def test_invalid_rating_returns_422(client, rating):
    response = client[0].post(f"/bookings/{BOOKING_ID}/review", json={"rating": rating})
    assert response.status_code == 422


def test_report_without_subject_returns_422(client):
    response = client[0].post("/reports", json={"reason": "Problem"})
    assert response.status_code == 422


def test_report_with_booking_and_matching_charger_returns_422(client):
    response = client[0].post(
        "/reports",
        json={
            "booking_id": str(BOOKING_ID),
            "charger_id": str(CHARGER_ID),
            "reason": "Problem",
        },
    )
    assert response.status_code == 422


def test_report_with_booking_and_inconsistent_charger_returns_422(client):
    response = client[0].post(
        "/reports",
        json={
            "booking_id": str(BOOKING_ID),
            "charger_id": str(OTHER_CHARGER_ID),
            "reason": "Problem",
        },
    )
    assert response.status_code == 422


def test_booking_only_report_is_created(client):
    response = client[0].post(
        "/reports", json={"booking_id": str(BOOKING_ID), "reason": "Problem"}
    )
    assert response.status_code == 201
    assert response.json()["booking_id"] == str(BOOKING_ID)
    assert response.json()["charger_id"] is None


def test_charger_only_report_is_created(client):
    response = client[0].post(
        "/reports", json={"charger_id": str(CHARGER_ID), "reason": "Problem"}
    )
    assert response.status_code == 201
    assert response.json()["booking_id"] is None
    assert response.json()["charger_id"] == str(CHARGER_ID)


def test_report_service_rejects_both_subjects(client):
    _, _, _, reports = client
    service = ReportService(reports)
    with pytest.raises(ReportValidationError, match="Exactly one subject is required"):
        service.create_report(DRIVER, BOOKING_ID, CHARGER_ID, "Problem")
    assert reports.reports == []


def test_report_on_other_users_booking_returns_404(client):
    test_client, user, _, _ = client
    user["id"] = OTHER_DRIVER
    response = test_client.post(
        "/reports", json={"booking_id": str(BOOKING_ID), "reason": "Problem"}
    )
    assert response.status_code == 404


def test_reports_mine_returns_only_callers_reports(client):
    test_client, _, _, reports = client
    test_client.post(
        "/reports", json={"charger_id": str(CHARGER_ID), "reason": "Problem"}
    )
    assert len(test_client.get("/reports/mine").json()) == 1
