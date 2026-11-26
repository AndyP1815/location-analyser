# Location Analyser

FastAPI service: send a location + a piece of text, get back which places mentioned in the
text are near that location.

## How it works

1. **Extract** place names from the text (spaCy NER if installed, regex heuristic otherwise).
2. **Geocode** each name with OpenStreetMap Nominatim. Ambiguous names ("Springfield") resolve
   to the match closest to your location.
3. **Measure** the haversine distance and flag anything within `radius_km` as nearby.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# Recommended for accurate place detection:
pip install -r requirements-nlp.txt
python -m spacy download en_core_web_sm
```

## Run

```bash
export GEOCODER_USER_AGENT="location-analyser/0.1 (you@example.com)"   # Nominatim asks for this
uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

## Try it

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 51.4416,
    "longitude": 5.4697,
    "radius_km": 30,
    "text": "We met in Helmond, then drove to Amsterdam and later visited Paris."
  }'
```

```json
{
  "origin": {"latitude": 51.4416, "longitude": 5.4697},
  "radius_km": 30.0,
  "places": [
    {"name": "Helmond", "matched_address": "Helmond, ...", "latitude": 51.48, "longitude": 5.66,
     "distance_km": 14.1, "is_nearby": true},
    {"name": "Amsterdam", "distance_km": 112.0, "is_nearby": false, "...": "..."},
    {"name": "Paris", "distance_km": 415.0, "is_nearby": false, "...": "..."}
  ],
  "unresolved": [],
  "any_nearby": true,
  "summary": "1 of 3 place(s) mentioned are within 30 km: Helmond (14.1 km)."
}
```

(Distances above are illustrative.)

## Tests

```bash
pytest
```

Tests use a fake geocoder, so they run offline.

## Notes

- Nominatim's public server allows ~1 request/second; the client rate-limits itself and caches
  lookups in memory. For real traffic, self-host Nominatim or implement the `Geocoder`
  protocol (`app/services/geocoder.py`) for another provider.
- Non-English text: set `SPACY_MODEL` (e.g. `nl_core_news_sm` for Dutch).
# location-analyser
