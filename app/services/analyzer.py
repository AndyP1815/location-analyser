
from ..schemas import AnalyzeRequest, AnalyzeResponse, Coordinates, PlaceResult
from .distance import haversine_km
from .extractor import extract_place_names
from .geocoder import Geocoder


CITY_RADIUS_KM = 5.0


def _summary(places: list[PlaceResult], unresolved: list[str], radius_km: float) -> str:
    if not places:
        if unresolved:
            return f"Found {len(unresolved)} possible place name(s) but couldn't locate any of them."
        return "No places could be identified in the text."

    nearby = [p for p in places if p.is_nearby]

    if not nearby:
        closest = places[0]
        return (
            f"None of the {len(places)} place(s) mentioned are within {radius_km:g} km. "
            f"Closest is {closest.name} at {closest.distance_km:.1f} km."
        )

    listed = ", ".join(f"{p.name} ({p.distance_km:.1f} km)" for p in nearby)
    return f"{len(nearby)} of {len(places)} place(s) mentioned are nearby: {listed}."


def analyze(req: AnalyzeRequest, geocoder: Geocoder) -> AnalyzeResponse:
    origin = (req.latitude, req.longitude)

    places: list[PlaceResult] = []
    unresolved: list[str] = []

    for name in extract_place_names(req.text):
        match = geocoder.geocode(name, near=origin)

        if match is None:
            unresolved.append(name)
            continue

        distance = haversine_km(
            *origin,
            match.latitude,
            match.longitude,
        )

        is_city = distance <= CITY_RADIUS_KM

        places.append(
            PlaceResult(
                name=name,
                matched_address=match.address,
                latitude=match.latitude,
                longitude=match.longitude,
                distance_km=round(distance, 2),
                is_nearby=distance <= req.radius_km,
                is_city=is_city,
            )
        )

    places.sort(key=lambda p: p.distance_km)

    return AnalyzeResponse(
        origin=Coordinates(latitude=req.latitude, longitude=req.longitude),
        radius_km=req.radius_km,
        places=places,
        unresolved=unresolved,
        any_nearby=any(p.is_nearby or p.is_city for p in places),
        summary=_summary(places, unresolved, req.radius_km),
    )
