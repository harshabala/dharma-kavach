from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import health, investigations
from app.routers.workspace import lookup
from app.routers.workspace import router as workspace_router

app = FastAPI(
    title="Dharma Kavach",
    description="Local-first investigative intelligence. Evidence first, claims second, inference last.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(investigations.router)
app.include_router(workspace_router)
app.include_router(lookup)


@app.get("/api")
def api_root() -> dict:
    return {
        "name": "Dharma Kavach",
        "principle": "evidence first, claims second, inference last",
    }
