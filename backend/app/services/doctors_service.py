import asyncio
import json
import logging
import math
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.db_models import Doctor, Hospital

logger = logging.getLogger("dermavision.doctors")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def geocode_address(query: str) -> Tuple[float, float, str]:
    # 1. Google Geocoding API when configured
    if settings.GOOGLE_MAPS_API_KEY:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": query, "key": settings.GOOGLE_MAPS_API_KEY},
            )
            data = resp.json()
            if data.get("status") == "OK" and data.get("results"):
                loc = data["results"][0]["geometry"]["location"]
                return float(loc["lat"]), float(loc["lng"]), data["results"][0]["formatted_address"]

    # 2. OpenStreetMap Nominatim Geocoding (no key required)
    async with httpx.AsyncClient(
        timeout=5.0, headers={"User-Agent": "DermaVisionHealthcareApp/1.0"}
    ) as client:
        resp = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"format": "json", "limit": 1, "q": query},
        )
        resp.raise_for_status()
        items = resp.json()
        if not items:
            raise ValueError(f"Could not find geographic coordinates for '{query}'.")
        return float(items[0]["lat"]), float(items[0]["lon"]), str(items[0]["display_name"])


def _classify_facility(name: str, tags: Dict[str, str]) -> Tuple[str, str]:
    lower_name = name.lower()
    spec = (tags.get("healthcare:speciality") or "").lower()
    if "wound" in lower_name or "ulcer" in lower_name:
        return "Wound Care Clinic", "Wound Care"
    if "dermatolog" in spec or "derma" in lower_name or "skin" in lower_name:
        return "Dermatology Clinic", "Dermatologist"
    if tags.get("amenity") == "hospital" or "hospital" in lower_name:
        return "Hospital", "Hospital / Multi-Specialty"
    return "General Physician / Clinic", "General Physician"


async def search_nearby_places(
    db: Session,
    lat: float,
    lon: float,
    radius_meters: int = 10000,
    city_hint: Optional[str] = None,
    pin_hint: Optional[str] = None,
) -> List[Dict[str, object]]:
    results, _, _ = await search_nearby_places_with_status(
        db=db,
        lat=lat,
        lon=lon,
        radius_meters=radius_meters,
        city_hint=city_hint,
        pin_hint=pin_hint,
    )
    return results


async def search_nearby_places_with_status(
    db: Session,
    lat: float,
    lon: float,
    radius_meters: int = 10000,
    city_hint: Optional[str] = None,
    pin_hint: Optional[str] = None,
) -> Tuple[List[Dict[str, object]], str, Optional[str]]:
    results: List[Dict[str, object]] = []

    if settings.GOOGLE_MAPS_API_KEY:
        async with httpx.AsyncClient(timeout=12.0) as client:
            for kw, default_type in [
                ("dermatologist", "Dermatology Clinic"),
                ("wound care clinic", "Wound Care Clinic"),
                ("hospital", "Hospital"),
                ("general physician clinic", "General Physician / Clinic"),
            ]:
                resp = await client.get(
                    "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
                    params={
                        "location": f"{lat},{lon}",
                        "radius": radius_meters,
                        "keyword": kw,
                        "key": settings.GOOGLE_MAPS_API_KEY,
                    },
                )
                data = resp.json()
                for place in data.get("results", [])[:6]:
                    loc = place.get("geometry", {}).get("location", {})
                    p_lat = float(loc.get("lat", lat))
                    p_lon = float(loc.get("lng", lon))
                    ext_id = f"gmaps-{place.get('place_id')}"
                    name = str(place.get("name", "Clinic"))
                    addr = str(place.get("vicinity") or "Address not provided")
                    results.append({
                        "external_id": ext_id,
                        "name": name,
                        "facility_type": default_type,
                        "specialisation": kw.title(),
                        "address": addr,
                        "distance_km": round(haversine_km(lat, lon, p_lat, p_lon), 2),
                        "phone": None,
                        "website": None,
                        "lat": p_lat,
                        "lon": p_lon,
                        "source": "Google Places API",
                    })
    else:
        overpass_query = f"""
        [out:json][timeout:5];
        (
          nwr["amenity"~"hospital|clinic|doctors"](around:{min(radius_meters, 6000)},{lat},{lon});
        );
        out center 35;
        """
        elements = []
        last_exc: Optional[Exception] = None
        overpass_urls = [
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
        ]
        async def _query_mirror(url: str) -> List[Dict[str, Any]]:
            async with httpx.AsyncClient(
                timeout=5.0,
                headers={"User-Agent": "DermaVisionHealthcareApp/1.0"},
            ) as client:
                resp = await client.post(url, data={"data": overpass_query})
                resp.raise_for_status()
                data = resp.json()
                if not isinstance(data, dict) or "elements" not in data:
                    raise ValueError("Unexpected Overpass response format")
                return data["elements"]

        elements: List[Dict[str, Any]] = []
        overpass_ok = False
        tasks = [asyncio.create_task(_query_mirror(url)) for url in overpass_urls]
        pending = set(tasks)
        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                try:
                    elements = t.result()
                    overpass_ok = True
                    break
                except Exception as exc:
                    logger.warning("Overpass mirror failed: %s", exc)
            if overpass_ok:
                for p in pending:
                    p.cancel()
                break

        if not overpass_ok:
            logger.warning("All Overpass mirrors failed; falling back to cached DB records.")
            cached_results: List[Dict[str, Any]] = []
            h_query = db.query(Hospital)
            if city_hint:
                h_query = h_query.filter(Hospital.city.ilike(f"%{city_hint}%"))
            elif pin_hint:
                h_query = h_query.filter(Hospital.pin_code == pin_hint)
            else:
                return [], "unavailable", "Live facility directory is temporarily unavailable; please try again shortly."
            for h in h_query.limit(25).all():
                cached_results.append({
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
                    "distance_km": haversine_km(lat, lon, h.latitude, h.longitude),
                    "source_provider": "cached_database",
                })
            cached_results.sort(key=lambda r: r["distance_km"])
            if cached_results:
                return (
                    cached_results,
                    "cached_database",
                    "Live facility directory is temporarily unavailable; showing cached hospital records.",
                )
            return [], "unavailable", "Live facility directory is temporarily unavailable; please try again shortly."

        seen = set()
        for el in elements:
            tags = el.get("tags") or {}
            name = tags.get("name") or tags.get("name:en")
            if not name:
                continue
            p_lat = el.get("lat") or (el.get("center") or {}).get("lat")
            p_lon = el.get("lon") or (el.get("center") or {}).get("lon")
            if p_lat is None or p_lon is None:
                continue
            p_lat = float(p_lat)
            p_lon = float(p_lon)

            dedupe = (name.lower(), round(p_lat, 4), round(p_lon, 4))
            if dedupe in seen:
                continue
            seen.add(dedupe)

            addr_parts = [
                tags.get("addr:housenumber"),
                tags.get("addr:street"),
                tags.get("addr:suburb") or tags.get("addr:neighbourhood"),
                tags.get("addr:city") or tags.get("addr:town"),
                tags.get("addr:postcode"),
            ]
            addr = ", ".join(p for p in addr_parts if p) or tags.get("addr:full") or "Street address not listed in OpenStreetMap"
            fac_type, spec = _classify_facility(name, tags)
            ext_id = f"osm-{el.get('type')}-{el.get('id')}"

            results.append({
                "external_id": ext_id,
                "name": name,
                "facility_type": fac_type,
                "specialisation": spec,
                "address": addr,
                "distance_km": round(haversine_km(lat, lon, p_lat, p_lon), 2),
                "phone": tags.get("phone") or tags.get("contact:phone"),
                "website": tags.get("website") or tags.get("contact:website"),
                "lat": p_lat,
                "lon": p_lon,
                "source": "OpenStreetMap",
            })

    # Cache verified real entries into hospitals & doctors tables
    for item in results:
        ext_id = str(item["external_id"])
        hosp = db.query(Hospital).filter(Hospital.external_id == ext_id).first()
        if not hosp:
            hosp = Hospital(
                external_id=ext_id,
                name=str(item["name"]),
                facility_type=str(item["facility_type"]),
                address=str(item["address"]),
                city=city_hint,
                pin_code=pin_hint,
                latitude=float(item["lat"]),
                longitude=float(item["lon"]),
                phone=item["phone"],
                website=item["website"],
                source=str(item["source"]),
            )
            db.add(hosp)
            db.flush()

        if item["specialisation"] in ("Dermatologist", "General Physician", "Wound Care"):
            doc = db.query(Doctor).filter(Doctor.external_id == ext_id).first()
            if not doc:
                doc = Doctor(
                    external_id=ext_id,
                    name=str(item["name"]),
                    specialisation=str(item["specialisation"]),
                    hospital_id=hosp.id,
                    address=str(item["address"]),
                    city=city_hint,
                    pin_code=pin_hint,
                    latitude=float(item["lat"]),
                    longitude=float(item["lon"]),
                    phone=item["phone"],
                    website=item["website"],
                    source=str(item["source"]),
                )
                db.add(doc)

    db.commit()

    priority = {"Dermatology Clinic": 0, "Wound Care Clinic": 1, "Hospital": 2, "General Physician / Clinic": 3}
    results.sort(key=lambda x: (priority.get(str(x["facility_type"]), 4), float(x["distance_km"])))
    provider_name = "google_places" if settings.GOOGLE_MAPS_API_KEY else "openstreetmap_overpass"
    return results[:24], provider_name, None
