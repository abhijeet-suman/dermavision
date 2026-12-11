from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.security import get_current_user
from ..models.db_models import User
from ..services.doctors_service import geocode_address, search_nearby_places

router = APIRouter(prefix="/api/doctors", tags=["Nearby Doctors & Hospitals"])


@router.get("/nearby")
async def get_nearby_doctors(
    lat: Optional[float] = Query(None, ge=-90.0, le=90.0),
    lon: Optional[float] = Query(None, ge=-180.0, le=180.0),
    query: Optional[str] = Query(None),
    radius_meters: int = Query(12000, ge=1000, le=50000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    location_label = ""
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
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Location lookup service unavailable: {exc}")

    try:
        facilities = await search_nearby_places(
            db=db,
            lat=lat,
            lon=lon,
            radius_meters=radius_meters,
            city_hint=city_hint,
            pin_hint=pin_hint,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Directory service unavailable: {exc}")

    return {
        "search_center": {"lat": lat, "lon": lon, "label": location_label},
        "provider": "Google Places API" if settings.GOOGLE_MAPS_API_KEY else "OpenStreetMap Overpass",
        "count": len(facilities),
        "facilities": facilities,
    }
