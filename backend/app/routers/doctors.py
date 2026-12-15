import logging
import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.security import get_current_user
from ..models.db_models import Hospital, User
from ..services.doctors_service import geocode_address, search_nearby_places_with_status

router = APIRouter(prefix="/api/doctors", tags=["Nearby Doctors & Hospitals"])
logger = logging.getLogger("dermavision.doctors")


@router.get("/nearby")
async def get_nearby_doctors(
    lat: Optional[float] = Query(None, ge=-90.0, le=90.0),
    lon: Optional[float] = Query(None, ge=-180.0, le=180.0),
    query: Optional[str] = Query(None),
    radius_meters: int = Query(12000, ge=1000, le=50000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t_start = time.perf_counter()
    profile = current_user.profile
    location_label = ""
    explicit_query = (query or "").strip()
    if explicit_query:
        city_hint = explicit_query
        pin_hint = explicit_query if explicit_query.isdigit() else None
    else:
        city_hint = profile.city if profile else None
        pin_hint = profile.pin_code if profile else None

    if lat is not None and lon is not None:
        location_label = f"GPS Coordinates ({lat:.4f}, {lon:.4f})"
    else:
        search_text = (query or "").strip()
        if not search_text and profile:
            parts = [p for p in (profile.locality, profile.city, profile.state, profile.pin_code) if p]
            search_text = ", ".join(parts)
        if not search_text:
            raise HTTPException(
                status_code=400,
                detail="Please enter a city/PIN code or enable browser location permission.",
            )
        try:
            lat, lon, location_label = await geocode_address(search_text)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except Exception:
            cached = (
                db.query(Hospital)
                .filter(
                    (Hospital.city.ilike(f"%{search_text}%"))
                    | (Hospital.pin_code == search_text)
                )
                .limit(25)
                .all()
            )
            facilities = [
                {
                    "external_id": h.external_id,
                    "name": h.name,
                    "facility_type": h.facility_type,
                    "specialty": "Dermatology / General Care",
                    "address": h.address,
                    "city": h.city,
                    "pin_code": h.pin_code,
                    "phone": h.phone,
                    "lat": h.latitude,
                    "lon": h.longitude,
                    "distance_km": None,
                    "source_provider": "cached_database",
                }
                for h in cached
            ]
            return {
                "search_center": {"lat": None, "lon": None, "label": search_text},
                "provider": "cached_database" if facilities else "unavailable",
                "facilities": facilities,
                "note": (
                    "Live location lookup is temporarily unavailable; showing cached hospital records."
                    if facilities
                    else "Live location lookup is temporarily unavailable and no cached records matched your search."
                ),
            }

    try:
        facilities, provider, note = await search_nearby_places_with_status(
            db=db,
            lat=lat,
            lon=lon,
            radius_meters=radius_meters,
            city_hint=city_hint,
            pin_hint=pin_hint,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Directory service unavailable: {exc}")

    logger.info(
        "GET /api/doctors/nearby completed in %.2fs (provider=%s, count=%d)",
        time.perf_counter() - t_start,
        provider,
        len(facilities),
    )
    return {
        "search_center": {"lat": lat, "lon": lon, "label": location_label},
        "provider": provider,
        "count": len(facilities),
        "facilities": facilities,
        "note": note,
    }
