"""Generate bundled India groundwater monitoring dataset."""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

RECORDS_PER_STATE = 120
RANDOM_SEED = 42

STATES_AND_UTS: list[dict[str, float | str]] = [
    {"state_name": "Andhra Pradesh", "lat_min": 12.6, "lat_max": 19.1, "lng_min": 76.7, "lng_max": 84.8, "base_level": 12.0},
    {"state_name": "Arunachal Pradesh", "lat_min": 26.6, "lat_max": 29.5, "lng_min": 91.5, "lng_max": 97.4, "base_level": 6.5},
    {"state_name": "Assam", "lat_min": 24.1, "lat_max": 27.9, "lng_min": 89.7, "lng_max": 96.0, "base_level": 5.8},
    {"state_name": "Bihar", "lat_min": 24.3, "lat_max": 27.5, "lng_min": 83.3, "lng_max": 88.3, "base_level": 7.2},
    {"state_name": "Chhattisgarh", "lat_min": 17.8, "lat_max": 24.1, "lng_min": 80.2, "lng_max": 84.4, "base_level": 9.5},
    {"state_name": "Goa", "lat_min": 14.9, "lat_max": 15.8, "lng_min": 73.7, "lng_max": 74.3, "base_level": 4.5},
    {"state_name": "Gujarat", "lat_min": 20.1, "lat_max": 24.7, "lng_min": 68.2, "lng_max": 74.5, "base_level": 14.0},
    {"state_name": "Haryana", "lat_min": 27.7, "lat_max": 30.9, "lng_min": 74.5, "lng_max": 77.6, "base_level": 11.5},
    {"state_name": "Himachal Pradesh", "lat_min": 30.4, "lat_max": 33.2, "lng_min": 75.6, "lng_max": 79.0, "base_level": 8.0},
    {"state_name": "Jharkhand", "lat_min": 22.0, "lat_max": 25.3, "lng_min": 83.3, "lng_max": 87.9, "base_level": 8.8},
    {"state_name": "Karnataka", "lat_min": 11.6, "lat_max": 18.5, "lng_min": 74.0, "lng_max": 78.6, "base_level": 10.5},
    {"state_name": "Kerala", "lat_min": 8.2, "lat_max": 12.8, "lng_min": 74.9, "lng_max": 77.4, "base_level": 3.8},
    {"state_name": "Madhya Pradesh", "lat_min": 21.1, "lat_max": 26.9, "lng_min": 74.0, "lng_max": 82.8, "base_level": 11.0},
    {"state_name": "Maharashtra", "lat_min": 15.6, "lat_max": 22.0, "lng_min": 72.6, "lng_max": 80.9, "base_level": 10.0},
    {"state_name": "Manipur", "lat_min": 23.8, "lat_max": 25.7, "lng_min": 93.0, "lng_max": 94.8, "base_level": 6.0},
    {"state_name": "Meghalaya", "lat_min": 25.0, "lat_max": 26.1, "lng_min": 89.8, "lng_max": 92.8, "base_level": 5.5},
    {"state_name": "Mizoram", "lat_min": 22.1, "lat_max": 24.5, "lng_min": 92.3, "lng_max": 93.4, "base_level": 6.2},
    {"state_name": "Nagaland", "lat_min": 25.2, "lat_max": 27.0, "lng_min": 93.3, "lng_max": 95.2, "base_level": 6.8},
    {"state_name": "Odisha", "lat_min": 17.8, "lat_max": 22.6, "lng_min": 81.3, "lng_max": 87.5, "base_level": 8.5},
    {"state_name": "Punjab", "lat_min": 29.5, "lat_max": 32.5, "lng_min": 73.9, "lng_max": 76.9, "base_level": 12.5},
    {"state_name": "Rajasthan", "lat_min": 23.0, "lat_max": 30.2, "lng_min": 69.5, "lng_max": 78.2, "base_level": 22.0},
    {"state_name": "Sikkim", "lat_min": 27.0, "lat_max": 28.1, "lng_min": 88.0, "lng_max": 88.9, "base_level": 7.0},
    {"state_name": "Tamil Nadu", "lat_min": 8.1, "lat_max": 13.5, "lng_min": 76.2, "lng_max": 80.3, "base_level": 7.5},
    {"state_name": "Telangana", "lat_min": 15.8, "lat_max": 19.9, "lng_min": 77.2, "lng_max": 81.8, "base_level": 11.8},
    {"state_name": "Tripura", "lat_min": 22.9, "lat_max": 24.5, "lng_min": 91.2, "lng_max": 92.3, "base_level": 6.5},
    {"state_name": "Uttar Pradesh", "lat_min": 23.9, "lat_max": 30.4, "lng_min": 77.1, "lng_max": 84.7, "base_level": 9.0},
    {"state_name": "Uttarakhand", "lat_min": 28.7, "lat_max": 31.0, "lng_min": 77.5, "lng_max": 81.0, "base_level": 8.5},
    {"state_name": "West Bengal", "lat_min": 21.5, "lat_max": 27.2, "lng_min": 85.8, "lng_max": 89.9, "base_level": 7.0},
    {"state_name": "Andaman and Nicobar Islands", "lat_min": 6.7, "lat_max": 13.7, "lng_min": 92.2, "lng_max": 94.3, "base_level": 4.0},
    {"state_name": "Chandigarh", "lat_min": 30.67, "lat_max": 30.79, "lng_min": 76.72, "lng_max": 76.85, "base_level": 11.0},
    {"state_name": "Dadra and Nagar Haveli and Daman and Diu", "lat_min": 20.0, "lat_max": 20.5, "lng_min": 72.8, "lng_max": 73.2, "base_level": 9.0},
    {"state_name": "Delhi", "lat_min": 28.40, "lat_max": 28.88, "lng_min": 76.84, "lng_max": 77.35, "base_level": 13.5},
    {"state_name": "Jammu and Kashmir", "lat_min": 32.3, "lat_max": 35.5, "lng_min": 74.0, "lng_max": 80.0, "base_level": 9.5},
    {"state_name": "Ladakh", "lat_min": 32.5, "lat_max": 35.7, "lng_min": 76.0, "lng_max": 79.5, "base_level": 15.0},
    {"state_name": "Lakshadweep", "lat_min": 8.0, "lat_max": 12.0, "lng_min": 71.5, "lng_max": 74.0, "base_level": 3.5},
    {"state_name": "Puducherry", "lat_min": 11.75, "lat_max": 12.05, "lng_min": 79.70, "lng_max": 79.90, "base_level": 5.0},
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
    "well_depth_m",
    "aquifer_type",
    "station_type",
    "agency",
    "last_updated",
]


def _random_date(rng: random.Random) -> str:
    start = date(2024, 1, 1)
    offset = rng.randint(0, 500)
    return (start + timedelta(days=offset)).isoformat()


def generate_records() -> list[dict[str, str | float]]:
    rng = random.Random(RANDOM_SEED)
    records: list[dict[str, str | float]] = []

    for state in STATES_AND_UTS:
        state_name = str(state["state_name"])
        state_code = "".join(part[0] for part in state_name.upper().split() if part)[:4]
        base_level = float(state["base_level"])

        for index in range(1, RECORDS_PER_STATE + 1):
            lat = round(rng.uniform(float(state["lat_min"]), float(state["lat_max"])), 4)
            lng = round(rng.uniform(float(state["lng_min"]), float(state["lng_max"])), 4)
            water_level = round(max(1.5, rng.gauss(base_level, base_level * 0.18)), 2)
            well_depth = round(water_level + rng.uniform(8, 45), 1)

            records.append(
                {
                    "station_id": f"{state_code}-{index:04d}",
                    "state_name": state_name,
                    "district_name": f"{state_name} District {(index % 25) + 1}",
                    "station_name": f"{state_name} GW Station {index}",
                    "latitude": lat,
                    "longitude": lng,
                    "water_level_m": water_level,
                    "well_depth_m": well_depth,
                    "aquifer_type": rng.choice(AQUIFER_TYPES),
                    "station_type": rng.choice(STATION_TYPES),
                    "agency": rng.choice(AGENCIES),
                    "last_updated": _random_date(rng),
                }
            )

    return records


def write_dataset(output_path: Path) -> None:
    records = generate_records()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(records)

    by_state: dict[str, int] = {}
    for record in records:
        state = str(record["state_name"])
        by_state[state] = by_state.get(state, 0) + 1

    min_count = min(by_state.values())
    print(f"Wrote {len(records)} records to {output_path}")
    print(f"States/UTs covered: {len(by_state)}")
    print(f"Minimum records per state: {min_count}")


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    write_dataset(base_dir / "data" / "groundwater_india.csv")
