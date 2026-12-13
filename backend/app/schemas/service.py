from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, TypeAdapter, field_validator

image_url_adapter = TypeAdapter(HttpUrl)


class ServiceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=255)
    description: str | None = Field(None, max_length=300)
    image_url: str | None = Field(None, max_length=1024)

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        if value and image_url_adapter.validate_python(value).scheme != "https":
            raise ValueError("Use an HTTPS image URL")
        return value or None


class ServiceUpdate(ServiceCreate):
    pass


class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    image_url: str | None
    created_at: datetime
    updated_at: datetime
