import csv
import math
from pathlib import Path
from typing import Any


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_km * math.asin(math.sqrt(a))


def _parse_float(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _risk_counts(records: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"safe": 0, "moderate": 0, "critical": 0}
    for record in records:
        level = record.get("risk_level", "moderate")
        if level in counts:
            counts[level] += 1
    return counts


class GroundwaterStore:
    def __init__(self, csv_path: Path) -> None:
        self.csv_path = csv_path
        self._records: list[dict[str, Any]] | None = None

    def configured(self) -> bool:
        return self.csv_path.exists()

    def load_records(self) -> list[dict[str, Any]]:
        if self._records is not None:
            return self._records

        if not self.csv_path.exists():
            raise FileNotFoundError(f"Dataset not found: {self.csv_path}")

        records: list[dict[str, Any]] = []
        with self.csv_path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                lat = _parse_float(row.get("latitude"))
                lng = _parse_float(row.get("longitude"))
                level = _parse_float(row.get("water_level_m"))
                if lat is None or lng is None or level is None:
                    continue

                risk_level = str(row.get("risk_level", "moderate")).strip().lower()
                if risk_level not in {"safe", "moderate", "critical"}:
                    risk_level = "moderate"

                records.append(
                    {
                        "station_id": row.get("station_id", ""),
                        "state_name": str(row.get("state_name", "")).strip(),
                        "district_name": str(row.get("district_name", "")).strip(),
                        "station_name": str(row.get("station_name", "Unknown Station")).strip(),
                        "lat": lat,
                        "lng": lng,
                        "water_level": level,
                        "g_index": _parse_float(row.get("g_index")),
                        "risk_level": risk_level,
                        "well_depth_m": _parse_float(row.get("well_depth_m")),
                        "aquifer_type": row.get("aquifer_type", ""),
                        "station_type": row.get("station_type", ""),
                        "agency": row.get("agency", ""),
                        "last_updated": str(row.get("last_updated", "unknown")).strip(),
                    }
                )

        if not records:
            raise ValueError("No usable records found in groundwater dataset")

        self._records = records
        return self._records

    def dataset_stats(self) -> dict[str, Any]:
        records = self.load_records()
        by_state: dict[str, list[dict[str, Any]]] = {}
        for record in records:
            by_state.setdefault(record["state_name"], []).append(record)

        totals = _risk_counts(records)
        state_stats = []
        for state, state_records in sorted(by_state.items()):
            levels = [record["water_level"] for record in state_records]
            risk = _risk_counts(state_records)
            state_stats.append(
                {
                    "state_name": state,
                    "station_count": len(state_records),
                    "safe_count": risk["safe"],
                    "moderate_count": risk["moderate"],
                    "critical_count": risk["critical"],
                    "avg_water_level_m": round(sum(levels) / len(levels), 2),
                    "min_water_level_m": round(min(levels), 2),
                    "max_water_level_m": round(max(levels), 2),
                }
            )

        return {
            "total_stations": len(records),
            "states_and_uts": len(by_state),
            "min_stations_per_state": min(len(items) for items in by_state.values()),
            "safe_count": totals["safe"],
            "moderate_count": totals["moderate"],
            "critical_count": totals["critical"],
            "states": state_stats,
        }

    def list_states(self) -> list[dict[str, Any]]:
        return self.dataset_stats()["states"]

    def records_for_state(self, state_name: str) -> list[dict[str, Any]]:
        needle = state_name.strip().lower()
        return [
            record
            for record in self.load_records()
            if record["state_name"].lower() == needle
        ]

    def nearest_station(
        self,
        lat: float,
        lng: float,
        state_hint: str | None = None,
        risk_hint: str | None = None,
    ) -> dict[str, Any]:
        records = self.load_records()
        candidates = records

        if state_hint:
            hint = state_hint.strip().lower()
            state_matches = [
                record for record in records if record["state_name"].lower() == hint
            ]
            if state_matches:
                candidates = state_matches

        if risk_hint:
            risk = risk_hint.strip().lower()
            risk_matches = [
                record for record in candidates if record["risk_level"] == risk
            ]
            if risk_matches:
                candidates = risk_matches

        best: dict[str, Any] | None = None
        best_distance = float("inf")
        for record in candidates:
            distance = _haversine_km(lat, lng, record["lat"], record["lng"])
            if distance < best_distance:
                best_distance = distance
                best = record

        if best is None:
            raise ValueError("No nearby groundwater station found")

        return {
            **best,
            "distance_km": round(best_distance, 2),
        }

    def state_summary(self, state_name: str) -> dict[str, Any]:
        records = self.records_for_state(state_name)
        if not records:
            raise ValueError(f"State not found: {state_name}")

        levels = [record["water_level"] for record in records]
        lats = [record["lat"] for record in records]
        lngs = [record["lng"] for record in records]
        risk = _risk_counts(records)

        return {
            "state_name": records[0]["state_name"],
            "station_count": len(records),
            "safe_count": risk["safe"],
            "moderate_count": risk["moderate"],
            "critical_count": risk["critical"],
            "avg_water_level_m": round(sum(levels) / len(levels), 2),
            "min_water_level_m": round(min(levels), 2),
            "max_water_level_m": round(max(levels), 2),
            "center_lat": round(sum(lats) / len(lats), 4),
            "center_lng": round(sum(lngs) / len(lngs), 4),
        }
