import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.database import Base, SessionLocal, engine
from .routers import assessments, auth, doctors, knowledge, reports, wounds
from .services.skin_classifier_service import skin_classifier_service
from .services.knowledge_seed import ensure_seeded, seed_medical_knowledge
from .services.wound_seg_service import wound_seg_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


from sqlalchemy import text

def init_db_tables() -> None:
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        try:
            conn.execute(text("ALTER TABLE wound_measurements ADD COLUMN tissue_breakdown_json TEXT NOT NULL DEFAULT '[]'"))
        except Exception:
            pass


def init_db_and_seed() -> None:
    init_db_tables()
    db = SessionLocal()
    try:
        seed_medical_knowledge(db)
    finally:
        db.close()


def _seed_in_background() -> None:
    db = SessionLocal()
    try:
        ensure_seeded(db)
    except Exception:
        logging.getLogger(__name__).exception("Background knowledge seeding failed")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_tables()
    # Defer loading indian_skin_conditions.json until after app boot completes
    bg_task = asyncio.create_task(asyncio.to_thread(_seed_in_background))
    yield
    if not bg_task.done():
        bg_task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="DermaVision Skin & Wound Health Management Platform API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(assessments.router)
app.include_router(wounds.router)
app.include_router(knowledge.router)
app.include_router(doctors.router)
app.include_router(reports.router)


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "skin_classifier": skin_classifier_service.status_info,
        "wound_segmentation": wound_seg_service.status_info,
        "maps_provider": "google_places" if settings.GOOGLE_MAPS_API_KEY else "openstreetmap_overpass",
    }
