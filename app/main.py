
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


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_endpoint(
    req: AnalyzeRequest,
    geocoder: Geocoder = Depends(get_geocoder),
) -> AnalyzeResponse:
    try:
        # Resolve location + country when coordinates aren't provided.
        if req.latitude is None or req.longitude is None:

            if not req.location:
                raise HTTPException(
                    status_code=422,
                    detail="Please provide a location or latitude and longitude.",
                )

            search_location = req.location.strip()

            if req.country:
                search_location = f"{search_location}, {req.country.strip()}"

            origin_match = geocoder.geocode(
                search_location,
                near=None,
            )

            if origin_match is None:
                raise HTTPException(
                    status_code=422,
                    detail=f"Could not resolve location: {search_location}",
                )

            # Create a request containing the resolved coordinates.
            req = req.model_copy(
                update={
                    "latitude": origin_match.latitude,
                    "longitude": origin_match.longitude,
                }
            )

        return analyze(req, geocoder)

    except GeocodingError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Geocoding service error: {exc}",
        ) from exc
