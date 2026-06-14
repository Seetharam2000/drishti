"""Generate bundled India groundwater monitoring dataset."""

from __future__ import annotations

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

RECORDS_PER_STATE = 120
SAFE_COUNT = 50
MODERATE_COUNT = 40
CRITICAL_COUNT = 30
RANDOM_SEED = 42

# Hardcoded water levels → G-Index (H_mean=10, sigma=2.5, C/L=0.3)
RISK_PROFILES = {
    "safe": {"water_level_m": 12.0, "g_index": 0.65},
    "moderate": {"water_level_m": 9.0, "g_index": -0.55},
    "critical": {"water_level_m": 6.5, "g_index": -1.55},
}

STATES_AND_UTS: list[dict[str, float | str]] = [
    {"state_name": "Andhra Pradesh", "lat_min": 12.6, "lat_max": 19.1, "lng_min": 76.7, "lng_max": 84.8},
    {"state_name": "Arunachal Pradesh", "lat_min": 26.6, "lat_max": 29.5, "lng_min": 91.5, "lng_max": 97.4},
    {"state_name": "Assam", "lat_min": 24.1, "lat_max": 27.9, "lng_min": 89.7, "lng_max": 96.0},
    {"state_name": "Bihar", "lat_min": 24.3, "lat_max": 27.5, "lng_min": 83.3, "lng_max": 88.3},
    {"state_name": "Chhattisgarh", "lat_min": 17.8, "lat_max": 24.1, "lng_min": 80.2, "lng_max": 84.4},
    {"state_name": "Goa", "lat_min": 14.9, "lat_max": 15.8, "lng_min": 73.7, "lng_max": 74.3},
    {"state_name": "Gujarat", "lat_min": 20.1, "lat_max": 24.7, "lng_min": 68.2, "lng_max": 74.5},
    {"state_name": "Haryana", "lat_min": 27.7, "lat_max": 30.9, "lng_min": 74.5, "lng_max": 77.6},
    {"state_name": "Himachal Pradesh", "lat_min": 30.4, "lat_max": 33.2, "lng_min": 75.6, "lng_max": 79.0},
    {"state_name": "Jharkhand", "lat_min": 22.0, "lat_max": 25.3, "lng_min": 83.3, "lng_max": 87.9},
    {"state_name": "Karnataka", "lat_min": 11.6, "lat_max": 18.5, "lng_min": 74.0, "lng_max": 78.6},
    {"state_name": "Kerala", "lat_min": 8.2, "lat_max": 12.8, "lng_min": 74.9, "lng_max": 77.4},
    {"state_name": "Madhya Pradesh", "lat_min": 21.1, "lat_max": 26.9, "lng_min": 74.0, "lng_max": 82.8},
    {"state_name": "Maharashtra", "lat_min": 15.6, "lat_max": 22.0, "lng_min": 72.6, "lng_max": 80.9},
    {"state_name": "Manipur", "lat_min": 23.8, "lat_max": 25.7, "lng_min": 93.0, "lng_max": 94.8},
    {"state_name": "Meghalaya", "lat_min": 25.0, "lat_max": 26.1, "lng_min": 89.8, "lng_max": 92.8},
    {"state_name": "Mizoram", "lat_min": 22.1, "lat_max": 24.5, "lng_min": 92.3, "lng_max": 93.4},
    {"state_name": "Nagaland", "lat_min": 25.2, "lat_max": 27.0, "lng_min": 93.3, "lng_max": 95.2},
    {"state_name": "Odisha", "lat_min": 17.8, "lat_max": 22.6, "lng_min": 81.3, "lng_max": 87.5},
    {"state_name": "Punjab", "lat_min": 29.5, "lat_max": 32.5, "lng_min": 73.9, "lng_max": 76.9},
    {"state_name": "Rajasthan", "lat_min": 23.0, "lat_max": 30.2, "lng_min": 69.5, "lng_max": 78.2},
    {"state_name": "Sikkim", "lat_min": 27.0, "lat_max": 28.1, "lng_min": 88.0, "lng_max": 88.9},
    {"state_name": "Tamil Nadu", "lat_min": 8.1, "lat_max": 13.5, "lng_min": 76.2, "lng_max": 80.3},
    {"state_name": "Telangana", "lat_min": 15.8, "lat_max": 19.9, "lng_min": 77.2, "lng_max": 81.8},
    {"state_name": "Tripura", "lat_min": 22.9, "lat_max": 24.5, "lng_min": 91.2, "lng_max": 92.3},
    {"state_name": "Uttar Pradesh", "lat_min": 23.9, "lat_max": 30.4, "lng_min": 77.1, "lng_max": 84.7},
    {"state_name": "Uttarakhand", "lat_min": 28.7, "lat_max": 31.0, "lng_min": 77.5, "lng_max": 81.0},
    {"state_name": "West Bengal", "lat_min": 21.5, "lat_max": 27.2, "lng_min": 85.8, "lng_max": 89.9},
    {"state_name": "Andaman and Nicobar Islands", "lat_min": 6.7, "lat_max": 13.7, "lng_min": 92.2, "lng_max": 94.3},
    {"state_name": "Chandigarh", "lat_min": 30.67, "lat_max": 30.79, "lng_min": 76.72, "lng_max": 76.85},
    {"state_name": "Dadra and Nagar Haveli and Daman and Diu", "lat_min": 20.0, "lat_max": 20.5, "lng_min": 72.8, "lng_max": 73.2},
    {"state_name": "Delhi", "lat_min": 28.40, "lat_max": 28.88, "lng_min": 76.84, "lng_max": 77.35},
    {"state_name": "Jammu and Kashmir", "lat_min": 32.3, "lat_max": 35.5, "lng_min": 74.0, "lng_max": 80.0},
    {"state_name": "Ladakh", "lat_min": 32.5, "lat_max": 35.7, "lng_min": 76.0, "lng_max": 79.5},
    {"state_name": "Lakshadweep", "lat_min": 8.0, "lat_max": 12.0, "lng_min": 71.5, "lng_max": 74.0},
    {"state_name": "Puducherry", "lat_min": 11.75, "lat_max": 12.05, "lng_min": 79.70, "lng_max": 79.90},
]

AQUIFER_TYPES = ["Alluvial", "Hard Rock", "Basalt", "Laterite", "Semi-confined"]
STATION_TYPES = ["Observation Well", "Piezometer", "Dug Well", "Bore Well"]
AGENCIES = ["CGWB", "State GW Dept", "NWIC", "District GW Cell"]

FIELDNAMES = [
    "station_id",
    "state_name",
    "district_name",
    "station_name",
    "latitude",
    "longitude",
    "water_level_m",
    "g_index",
    "risk_level",
    "well_depth_m",
    "aquifer_type",
    "station_type",
    "agency",
    "last_updated",
]


def _risk_schedule() -> list[str]:
    return (
        ["safe"] * SAFE_COUNT
        + ["moderate"] * MODERATE_COUNT
        + ["critical"] * CRITICAL_COUNT
    )


def _random_date(rng: random.Random) -> str:
    start = date(2024, 1, 1)
    offset = rng.randint(0, 500)
    return (start + timedelta(days=offset)).isoformat()


def _load_ward_pins(base_dir: Path) -> list[dict[str, str | float]]:
    wards_path = base_dir / "data" / "wards.json"
    with wards_path.open(encoding="utf-8") as handle:
        wards = json.load(handle)
    return [
        {
            "name": ward["name"],
            "lat": ward["lat"],
            "lng": ward["lng"],
            "risk_level": ward["risk_level"],
            "ward_id": ward["ward_id"],
        }
        for ward in wards
    ]


def _make_record(
    rng: random.Random,
    state_name: str,
    state_code: str,
    index: int,
    risk_level: str,
    lat: float,
    lng: float,
    station_name: str | None = None,
) -> dict[str, str | float]:
    profile = RISK_PROFILES[risk_level]
    water_level = round(profile["water_level_m"] + rng.uniform(-0.3, 0.3), 2)
    g_index = round(profile["g_index"] + rng.uniform(-0.08, 0.08), 3)

    return {
        "station_id": f"{state_code}-{index:04d}",
        "state_name": state_name,
        "district_name": f"{state_name} District {(index % 25) + 1}",
        "station_name": station_name or f"{state_name} GW Station {index}",
        "latitude": round(lat, 4),
        "longitude": round(lng, 4),
        "water_level_m": water_level,
        "g_index": g_index,
        "risk_level": risk_level,
        "well_depth_m": round(water_level + rng.uniform(8, 45), 1),
        "aquifer_type": rng.choice(AQUIFER_TYPES),
        "station_type": rng.choice(STATION_TYPES),
        "agency": rng.choice(AGENCIES),
        "last_updated": _random_date(rng),
    }


def generate_records(base_dir: Path) -> list[dict[str, str | float]]:
    rng = random.Random(RANDOM_SEED)
    records: list[dict[str, str | float]] = []
    ward_pins = _load_ward_pins(base_dir)

    for state in STATES_AND_UTS:
        state_name = str(state["state_name"])
        state_code = "".join(part[0] for part in state_name.upper().split() if part)[:4]
        schedule = _risk_schedule()
        index = 1

        if state_name == "Telangana":
            ward_risk_used = {"safe": 0, "moderate": 0, "critical": 0}
            for ward in ward_pins:
                risk_level = str(ward["risk_level"])
                ward_risk_used[risk_level] = ward_risk_used.get(risk_level, 0) + 1
                records.append(
                    _make_record(
                        rng,
                        state_name,
                        state_code,
                        index,
                        risk_level,
                        float(ward["lat"]),
                        float(ward["lng"]),
                        station_name=f"{ward['name']} Monitoring Station",
                    )
                )
                index += 1

            remaining: list[str] = []
            for level, total in (
                ("safe", SAFE_COUNT),
                ("moderate", MODERATE_COUNT),
                ("critical", CRITICAL_COUNT),
            ):
                remaining.extend([level] * (total - ward_risk_used.get(level, 0)))

            for risk_level in remaining:
                lat = rng.uniform(float(state["lat_min"]), float(state["lat_max"]))
                lng = rng.uniform(float(state["lng_min"]), float(state["lng_max"]))
                records.append(
                    _make_record(rng, state_name, state_code, index, risk_level, lat, lng)
                )
                index += 1
            continue

        for risk_level in schedule:
            lat = rng.uniform(float(state["lat_min"]), float(state["lat_max"]))
            lng = rng.uniform(float(state["lng_min"]), float(state["lng_max"]))
            records.append(
                _make_record(rng, state_name, state_code, index, risk_level, lat, lng)
            )
            index += 1

    return records


def write_dataset(output_path: Path) -> None:
    base_dir = output_path.parent.parent
    records = generate_records(base_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(records)

    by_state: dict[str, dict[str, int]] = {}
    for record in records:
        state = str(record["state_name"])
        risk = str(record["risk_level"])
        by_state.setdefault(state, {"safe": 0, "moderate": 0, "critical": 0})
        by_state[state][risk] += 1

    print(f"Wrote {len(records)} records to {output_path}")
    print(f"States/UTs covered: {len(by_state)}")
    for state, counts in sorted(by_state.items())[:3]:
        print(f"  {state}: safe={counts['safe']} moderate={counts['moderate']} critical={counts['critical']}")
    print("  ...")


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    write_dataset(base_dir / "data" / "groundwater_india.csv")
