# Drishti — Groundwater Risk Engine

Real-time groundwater risk monitoring for Hyderabad wards using a **bundled all-India dataset**, with Telugu voice alerts powered by Sarvam AI.

## Features

- **Bundled dataset** — 4,320 groundwater stations across all 36 Indian states & UTs (120+ per region)
- **Risk scoring** — G-Index from nearest monitoring station with 15-minute caching
- **Interactive map** — Color-coded Hyderabad ward markers (safe / moderate / critical)
- **State explorer** — Browse groundwater stats for any Indian state or UT
- **Telugu alerts** — Translation + text-to-speech via Sarvam AI (optional)
- **No external data APIs** — Works offline with the included CSV dataset

## Quick Start

```bash
# 1. Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Optional: configure Sarvam AI for Telugu voice alerts
copy .env.example .env       # Windows
# Edit .env with your SARVAM_API_KEY

# 4. Run the server
python main.py
```

Open **http://localhost:8001** in your browser.

## Dataset

The app ships with `data/groundwater_india.csv` containing synthetic-but-realistic groundwater monitoring data:

| Field | Description |
|-------|-------------|
| `station_id` | Unique station identifier |
| `state_name` | Indian state or UT |
| `district_name` | District name |
| `station_name` | Monitoring station name |
| `latitude` / `longitude` | Station coordinates |
| `water_level_m` | Depth to water level (m bgl) |
| `well_depth_m` | Total well depth |
| `aquifer_type` | Aquifer classification |
| `last_updated` | Observation date |

To regenerate the dataset:

```bash
python scripts/generate_dataset.py
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Dashboard UI |
| GET | `/drishti/health` | Server health & dataset status |
| GET | `/drishti/dataset/stats` | Full dataset statistics |
| GET | `/drishti/states` | List all states with station counts |
| GET | `/drishti/states/{name}/summary` | Summary for a single state |
| GET | `/drishti/wards` | List Hyderabad wards |
| GET | `/drishti/risk?ward_id=&lat=&lng=` | Risk for a single ward |
| GET | `/drishti/wards/bulk?ward_ids=W1,W2` | Bulk risk lookup |
| POST | `/drishti/alert` | Generate Telugu alert + audio |

## Risk Formula

```
G-Index = (H_current - H_mean) / σ_H − 0.5 × (C/L)
```

| G-Index | Risk Level |
|---------|------------|
| ≥ 0     | Safe       |
| ≥ −1    | Moderate   |
| < −1    | Critical   |

## Optional: Sarvam AI

Add `SARVAM_API_KEY` in `.env` for Telugu translation and voice alerts. Without it, alerts still work in English text only.
