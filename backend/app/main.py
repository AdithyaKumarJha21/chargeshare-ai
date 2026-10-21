from fastapi import FastAPI

from app.routes.chargers import router as chargers_router
from app.routes.bookings import router as bookings_router
from app.routes.discovery import router as discovery_router
from app.routes.profiles import router as profiles_router

app = FastAPI(title="ChargeShare AI API")
app.include_router(profiles_router)
app.include_router(chargers_router)
app.include_router(bookings_router)
app.include_router(discovery_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
