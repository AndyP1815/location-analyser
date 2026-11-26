from pydantic import BaseModel, Field, model_validator


class Coordinates(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class AnalyzeRequest(BaseModel):
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)

    location: str | None = Field(None, min_length=2)
    country: str | None = Field(None, min_length=2)

    text: str = Field(..., min_length=1, max_length=10_000)

    radius_km: float = Field(
        10.0,
        gt=0,
        le=20_000,
        description="Places within this distance count as nearby."
    )

    @model_validator(mode="after")
    def validate_origin(self):
        has_coordinates = (
            self.latitude is not None
            and self.longitude is not None
        )

        if not has_coordinates and not self.location:
            raise ValueError(
                "Provide either latitude/longitude or a location."
            )

        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                "Both latitude and longitude must be provided."
            )

        return self


class PlaceResult(BaseModel):
    name: str = Field(..., description="Place name as found in the text.")
    matched_address: str = Field(..., description="What the geocoder resolved it to.")
    latitude: float
    longitude: float
    distance_km: float
    is_nearby: bool
    is_city: bool


class AnalyzeResponse(BaseModel):
    origin: Coordinates
    radius_km: float
    places: list[PlaceResult]
    unresolved: list[str] = Field(
        default_factory=list, description="Names found in the text that could not be geocoded."
    )
    any_nearby: bool
    summary: str
