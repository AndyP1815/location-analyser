from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException

from .schemas import AnalyzeRequest, AnalyzeResponse
from .services.analyzer import analyze
from .services.geocoder import Geocoder, GeocodingError, NominatimGeocoder

app = FastAPI(
    title="Location Analyser",
    version="0.1.0",
    description="Send a location and some text; find out which places mentioned in the text are nearby.",
)


@lru_cache(maxsize=1)
def get_geocoder() -> Geocoder:
    return NominatimGeocoder()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Plain `def` (not async): FastAPI runs it in a threadpool, which suits the blocking geocoder.
@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_endpoint(req: AnalyzeRequest, geocoder: Geocoder = Depends(get_geocoder)) -> AnalyzeResponse:
    try:
        return analyze(req, geocoder)
    except GeocodingError as exc:
        raise HTTPException(status_code=502, detail=f"Geocoding service error: {exc}") from exc
