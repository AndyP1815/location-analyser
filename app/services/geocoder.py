"""Turn place names into coordinates using OpenStreetMap's Nominatim (via geopy).

Nominatim's usage policy: identify your app with a real User-Agent and stay under
1 request/second. For production traffic, self-host Nominatim or use a paid provider;
anything implementing the `Geocoder` protocol can be swapped in.
"""
import os
import threading
from dataclasses import dataclass
from typing import Protocol

from geopy.exc import GeopyError
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim

from .distance import haversine_km


class GeocodingError(Exception):
    """The upstream geocoding service failed."""


@dataclass(frozen=True)
class GeocodeResult:
    address: str
    latitude: float
    longitude: float


class Geocoder(Protocol):
    def geocode(
        self,
        query: str,
        near: tuple[float, float] | None = None,
    ) -> GeocodeResult | None: ...

class NominatimGeocoder:
    def __init__(self, user_agent: str | None = None, candidates: int = 5):
        agent = user_agent or os.getenv("GEOCODER_USER_AGENT", "location-analyser/0.1")
        self._candidates = candidates
        self._lookup = RateLimiter(
            Nominatim(user_agent=agent, timeout=10).geocode,
            min_delay_seconds=1.1,
            max_retries=1,
            swallow_exceptions=False,
        )
        self._lock = threading.Lock()  # keeps the rate limit honest across worker threads
        self._cache: dict[str, list[GeocodeResult]] = {}

    def _search(self, query: str) -> list[GeocodeResult]:
        key = query.casefold()
        if key in self._cache:
            return self._cache[key]
        try:
            with self._lock:
                raw = self._lookup(query, exactly_one=False, limit=self._candidates) or []
        except GeopyError as exc:
            raise GeocodingError(str(exc)) from exc
        results = [GeocodeResult(r.address, r.latitude, r.longitude) for r in raw]
        self._cache[key] = results
        return results

    def geocode(
            self,
            query: str,
            near: tuple[float, float] | None = None,
    ) -> GeocodeResult | None:
        """Resolve query; if ambiguous, pick the match closest to near."""

        results = self._search(query)

        if not results:
            return None

        # Without reference coordinates, use Nominatim's first result.
        if near is None:
            return results[0]

        return min(
            results,
            key=lambda r: haversine_km(
                near[0],
                near[1],
                r.latitude,
                r.longitude,
            ),
        )
