import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sarvamai import SarvamAI

from groundwater_store import GroundwaterStore

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
GROUNDWATER_CSV = DATA_DIR / "groundwater_india.csv"

SARVAM_API_KEY = (os.getenv("SARVAM_API_KEY") or "").strip()

H_MEAN = 10.0
SIGMA_H = 2.5
C_OVER_L = 0.3
CACHE_TTL = 900

cache: dict[str, dict[str, Any]] = {}
groundwater_store = GroundwaterStore(GROUNDWATER_CSV)


def _load_wards() -> list[dict[str, Any]]:
    wards_path = DATA_DIR / "wards.json"
    with wards_path.open(encoding="utf-8") as f:
        return json.load(f)


wards_data: list[dict[str, Any]] = _load_wards()

app = FastAPI(title="Drishti - Groundwater Risk Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AlertRequest(BaseModel):
    ward_id: str
    g_index: float
    risk_level: str
    language: str = "te-IN"


def _risk_level_from_g_index(g_index: float) -> str:
    if g_index >= 0:
        return "safe"
    if g_index >= -1:
        return "moderate"
    return "critical"


def _get_cached(ward_id: str) -> dict[str, Any] | None:
    entry = cache.get(ward_id)
    if not entry:
        return None
    if time.time() - entry["timestamp"] >= CACHE_TTL:
        del cache[ward_id]
        return None
    return entry["data"]


def _set_cache(ward_id: str, data: dict[str, Any]) -> None:
    cache[ward_id] = {"data": data, "timestamp": time.time()}


def _risk_from_station(
    ward_id: str, station: dict[str, Any], source: str = "local_dataset"
) -> dict[str, Any]:
    h_current = float(station["water_level"])
    risk_level = station.get("risk_level") or _risk_level_from_g_index(
        station.get("g_index", 0)
    )
    g_index = station.get("g_index")
    if g_index is None:
        g_index = round(
            1.0 * ((h_current - H_MEAN) / SIGMA_H) - 0.5 * C_OVER_L,
            3,
        )
    else:
        g_index = round(float(g_index), 3)

    return {
        "ward_id": ward_id,
        "g_index": g_index,
        "risk_level": risk_level,
        "H_current": h_current,
        "station_name": station["station_name"],
        "station_id": station.get("station_id"),
        "state_name": station.get("state_name"),
        "district_name": station.get("district_name"),
        "last_updated": station["last_updated"],
        "distance_km": station.get("distance_km"),
        "source": source,
    }


async def calculate_risk_for_ward(
    ward_id: str, lat: float, lng: float, state_hint: str | None = None
) -> dict[str, Any]:
    cached = _get_cached(ward_id)
    if cached is not None:
        return {**cached, "source": "cache"}

    ward = next((w for w in wards_data if w["ward_id"] == ward_id), None)
    hint = state_hint or (ward.get("state") if ward else None)
    risk_hint = ward.get("risk_level") if ward else None

    station = await asyncio.to_thread(
        groundwater_store.nearest_station, lat, lng, hint, risk_hint
    )
    result = _risk_from_station(ward_id, station)
    _set_cache(ward_id, result)
    return result


@app.get("/drishti/risk")
async def get_risk(
    ward_id: str = Query(..., description="Ward ID"),
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    state: str | None = Query(None, description="State hint for nearest station"),
) -> dict[str, Any]:
    return await calculate_risk_for_ward(ward_id, lat, lng, state)


@app.post("/drishti/alert")
async def create_alert(request: AlertRequest) -> dict[str, Any]:
    ward = next((w for w in wards_data if w["ward_id"] == request.ward_id), None)
    ward_name = ward["name"] if ward else request.ward_id

    if request.risk_level == "critical":
        english_message = (
            f"URGENT: Groundwater in {ward_name} is critically low. "
            "Risk of contamination. Immediate action required."
        )
    elif request.risk_level == "moderate":
        english_message = (
            f"WARNING: Groundwater levels in {ward_name} are below normal. "
            "Monitor water usage carefully."
        )
    else:
        english_message = (
            f"Groundwater levels in {ward_name} are normal. No action needed."
        )

    telugu_text = english_message
    audio_base64 = ""
    sarvam_error = ""

    if SARVAM_API_KEY:
        try:
            client = SarvamAI(api_subscription_key=SARVAM_API_KEY)
            translate_result = client.text.translate(
                input=english_message,
                source_language_code="en-IN",
                target_language_code="te-IN",
                model="mayura:v1",
            )
            telugu_text = translate_result.translated_text

            tts_result = client.text_to_speech.convert(
                text=telugu_text,
                target_language_code="te-IN",
                speaker="anushka",
                model="bulbul:v2",
                output_audio_codec="wav",
            )
            audio_base64 = tts_result.audios[0] if tts_result.audios else ""
        except Exception as exc:
            sarvam_error = str(exc)
            telugu_text = english_message
            audio_base64 = ""

    return {
        "ward_id": request.ward_id,
        "english_message": english_message,
        "telugu_text": telugu_text,
        "audio_base64": audio_base64,
        "language": request.language,
        "sarvam_error": sarvam_error or None,
    }


@app.get("/")
async def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/drishti/wards")
async def list_wards() -> list[dict[str, Any]]:
    return wards_data


@app.get("/drishti/states")
async def list_states() -> list[dict[str, Any]]:
    return groundwater_store.list_states()


@app.get("/drishti/states/{state_name}/summary")
async def get_state_summary(state_name: str) -> dict[str, Any]:
    try:
        return groundwater_store.state_summary(state_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/drishti/dataset/stats")
async def get_dataset_stats() -> dict[str, Any]:
    return groundwater_store.dataset_stats()


@app.get("/drishti/health")
async def health_check() -> dict[str, Any]:
    stats = groundwater_store.dataset_stats()
    return {
        "status": "ok",
        "cache_size": len(cache),
        "ward_count": len(wards_data),
        "dataset_loaded": groundwater_store.configured(),
        "total_stations": stats["total_stations"],
        "states_and_uts": stats["states_and_uts"],
        "sarvam_configured": bool(SARVAM_API_KEY),
    }


@app.get("/drishti/wards/bulk")
async def get_bulk_risk(
    ward_ids: str = Query(..., description="Comma-separated ward IDs"),
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for ward_id in (w.strip() for w in ward_ids.split(",") if w.strip()):
        ward = next((w for w in wards_data if w["ward_id"] == ward_id), None)
        if ward:
            results.append(
                await calculate_risk_for_ward(
                    ward_id, ward["lat"], ward["lng"], ward.get("state")
                )
            )
        else:
            results.append(
                await calculate_risk_for_ward(ward_id, 0.0, 0.0)
            )
    return results


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=False)
