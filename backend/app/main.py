import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.chargers import router as chargers_router
from app.routes.bookings import router as bookings_router
from app.routes.discovery import router as discovery_router
from app.routes.profiles import router as profiles_router
from app.routes.reports import router as reports_router
from app.routes.sessions import router as sessions_router
from app.routes.reviews import router as reviews_router
from app.routes.host_dashboard import router as host_dashboard_router
from app.routes.availability import router as availability_router
from app.routes.vehicles import router as vehicles_router

app = FastAPI(title="ChargeShare AI API")
cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]
if not cors_origins:
    cors_origins = ["http://localhost:8081", "http://localhost:19006"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(profiles_router)
app.include_router(chargers_router)
app.include_router(bookings_router)
app.include_router(discovery_router)
app.include_router(sessions_router)
app.include_router(reviews_router)
app.include_router(reports_router)
app.include_router(host_dashboard_router)
app.include_router(vehicles_router)
app.include_router(availability_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
