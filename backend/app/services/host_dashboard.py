from datetime import datetime
from decimal import Decimal

from app.pricing import host_share
from app.repositories.host_dashboard import HostDashboardRepository


class HostDashboardService:
    def __init__(self, repository: HostDashboardRepository):
        self.repository = repository

    def list_chargers(self, host_id: str) -> list[dict]:
        return self.repository.list_chargers(host_id)

    def list_upcoming(self, host_id: str, now: datetime) -> list[dict]:
        return self.repository.list_upcoming(host_id, now)

    def list_history(self, host_id: str) -> list[dict]:
        return self.repository.list_history(host_id)

    def earnings(self, host_id: str) -> dict:
        rows = self.repository.completed_costs(host_id)
        earnings = sum(
            (host_share(row["estimated_cost"]) for row in rows),
            Decimal("0.00"),
        )
        return {
            "simulated": True,
            "simulated_earnings": earnings,
            "eligible_booking_count": len(rows),
            "currency": "INR",
            "note": (
                "Simulated. Completed bookings only. Excludes platform fee "
                "and cancellation fees."
            ),
        }
