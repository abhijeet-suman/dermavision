import asyncio
import json
import os
from pathlib import Path
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))


def _make_resp(status_code=200, json_data=None, text="", json_exc=None):
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            f"HTTP {status_code}", request=MagicMock(), response=resp
        )
    else:
        resp.raise_for_status.return_value = None
    if json_exc is not None:
        resp.json.side_effect = json_exc
    else:
        resp.json.return_value = json_data if json_data is not None else {}
    resp.text = text
    return resp


def test_overpass_mirror_retries_and_db_fallback():
    test_db = BACKEND_ROOT / "test_doctors_svc.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.models.db_models import Hospital
    from app.services.doctors_service import search_nearby_places

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    valid_overpass = {
        "elements": [
            {
                "type": "node",
                "lat": 12.9716,
                "lon": 77.5946,
                "tags": {"name": "City Skin Clinic", "amenity": "clinic"},
            },
            {
                "type": "way",
                "center": {"lat": 12.9720, "lon": 77.5950},
                "tags": {"name": "Indiranagar Way Hospital", "amenity": "hospital"},
            },
            {
                "type": "relation",
                "center": {"lat": 12.9730, "lon": 77.5960},
                "tags": {"name": "Metro Relation Doctors", "amenity": "doctors"},
            },
        ]
    }

    try:
        with SessionLocal() as db:
            # 1. First mirror returns HTML (JSONDecodeError), second succeeds
            html_resp = _make_resp(200, json_exc=json.JSONDecodeError("Expecting value", "", 0))
            ok_resp = _make_resp(200, json_data=valid_overpass)
            client_mock = MagicMock()
            client_mock.__aenter__ = AsyncMock(return_value=client_mock)
            client_mock.__aexit__ = AsyncMock(return_value=None)
            client_mock.post = AsyncMock(side_effect=[html_resp, ok_resp])

            with patch("app.services.doctors_service.httpx.AsyncClient", return_value=client_mock) as ac_mock:
                res = asyncio.run(search_nearby_places(db=db, lat=12.97, lon=77.59))
                assert ac_mock.call_args.kwargs.get("timeout") == 5.0
            assert len(res) == 3
            assert {r["name"] for r in res} == {
                "City Skin Clinic",
                "Indiranagar Way Hospital",
                "Metro Relation Doctors",
            }

            # 2. First mirror returns HTTP 429, next succeeds
            r429 = _make_resp(429)
            client_mock.post = AsyncMock(side_effect=[r429, ok_resp])
            with patch("app.services.doctors_service.httpx.AsyncClient", return_value=client_mock):
                res2 = asyncio.run(search_nearby_places(db=db, lat=12.97, lon=77.59))
            assert len(res2) == 3

            # 3. All mirrors fail (timeout / 504) & no cached DB records -> returns []
            client_mock.post = AsyncMock(side_effect=httpx.TimeoutException("timeout"))
            with patch("app.services.doctors_service.httpx.AsyncClient", return_value=client_mock):
                res_empty = asyncio.run(search_nearby_places(db=db, lat=12.97, lon=77.59))
            assert res_empty == []

            # 4. All mirrors fail & matching cached DB record exists -> returns cached_database
            db.add(
                Hospital(
                    external_id="cached-1",
                    name="Cached Derm Hospital",
                    facility_type="hospital",
                    address="MG Road",
                    city="Bengaluru",
                    pin_code="560001",
                    latitude=12.975,
                    longitude=77.595,
                    source="openstreetmap_overpass",
                )
            )
            db.commit()
            client_mock.post = AsyncMock(side_effect=httpx.TimeoutException("timeout"))
            with patch("app.services.doctors_service.httpx.AsyncClient", return_value=client_mock):
                res_cached = asyncio.run(
                    search_nearby_places(db=db, lat=12.97, lon=77.59, city_hint="Bengaluru")
                )
            assert len(res_cached) == 1
            assert res_cached[0]["name"] == "Cached Derm Hospital"
            assert res_cached[0]["lat"] == 12.975
            assert res_cached[0]["lon"] == 77.595
            assert res_cached[0]["source_provider"] == "cached_database"
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_doctors_endpoint_graceful_geocoding_failure():
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_doctors_geocode_fail.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import app, init_db_and_seed
    from app.models.db_models import Hospital

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with TestClient(app) as client:
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Geocode Tester",
                    "phone": "+919876543251",
                    "email": "geo_fail@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # 1. Geocoding timeout with no cached records -> 200 empty response (not 502)
            with patch(
                "app.routers.doctors.geocode_address",
                new=AsyncMock(side_effect=httpx.TimeoutException("timeout")),
            ):
                r_empty = client.get("/api/doctors/nearby?query=Bengaluru", headers=headers)
            assert r_empty.status_code == 200
            assert r_empty.json()["facilities"] == []
            assert r_empty.json()["provider"] == "unavailable"

            # 2. Geocoding 429 with matching cached hospital -> 200 cached_database
            with SessionLocal() as db:
                db.add(
                    Hospital(
                        external_id="geo-cached-1",
                        name="Bengaluru Skin Center",
                        facility_type="hospital",
                        address="Indiranagar",
                        city="Bengaluru",
                        pin_code="560038",
                        latitude=12.978,
                        longitude=77.640,
                        source="openstreetmap_overpass",
                    )
                )
                db.commit()

            with patch(
                "app.routers.doctors.geocode_address",
                new=AsyncMock(side_effect=httpx.HTTPStatusError("429", request=MagicMock(), response=_make_resp(429))),
            ):
                r_cached = client.get("/api/doctors/nearby?query=Bengaluru", headers=headers)
            assert r_cached.status_code == 200
            assert r_cached.json()["provider"] == "cached_database"
            assert len(r_cached.json()["facilities"]) == 1
            assert r_cached.json()["facilities"][0]["name"] == "Bengaluru Skin Center"

            # 5. Searching Indiranagar must NOT return cached Kengeri hospitals
            with SessionLocal() as db:
                db.add(
                    Hospital(
                        external_id="kengeri-1",
                        name="Kengeri Hospital",
                        facility_type="hospital",
                        address="Kengeri",
                        city="Kengeri",
                        pin_code="560060",
                        latitude=12.908,
                        longitude=77.482,
                        source="openstreetmap_overpass",
                    )
                )
                db.commit()

            with patch(
                "app.routers.doctors.geocode_address",
                new=AsyncMock(side_effect=httpx.TimeoutException("timeout")),
            ):
                r_ind = client.get("/api/doctors/nearby?query=Indiranagar", headers=headers)
            assert r_ind.status_code == 200
            assert r_ind.json()["facilities"] == []
            assert r_ind.json()["provider"] == "unavailable"
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()
