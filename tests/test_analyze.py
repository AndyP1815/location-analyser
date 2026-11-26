import pytest
from fastapi.testclient import TestClient

from app.main import app, get_geocoder
from app.services import analyzer
from app.services.distance import haversine_km
from app.services.geocoder import GeocodeResult

PLACES = {
    "Eindhoven": GeocodeResult("Eindhoven, Netherlands", 51.4416, 5.4697),
    "Paris": GeocodeResult("Paris, France", 48.8566, 2.3522),
}


class FakeGeocoder:
    def geocode(self, query, near):
        return PLACES.get(query)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(analyzer, "extract_place_names", lambda text: ["Eindhoven", "Paris", "Atlantis"])
    app.dependency_overrides[get_geocoder] = lambda: FakeGeocoder()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_haversine_known_distance():
    # Amsterdam -> Paris is roughly 430 km
    assert 420 < haversine_km(52.3676, 4.9041, 48.8566, 2.3522) < 440


def test_analyze(client):
    r = client.post("/analyze", json={"latitude": 51.4, "longitude": 5.5, "text": "x", "radius_km": 25})
    assert r.status_code == 200
    body = r.json()
    assert [p["name"] for p in body["places"]] == ["Eindhoven", "Paris"]  # sorted by distance
    assert body["places"][0]["is_nearby"] is True
    assert body["places"][1]["is_nearby"] is False
    assert body["unresolved"] == ["Atlantis"]
    assert body["any_nearby"] is True


def test_validation(client):
    r = client.post("/analyze", json={"latitude": 123, "longitude": 5.5, "text": "x"})
    assert r.status_code == 422
