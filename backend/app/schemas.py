"""Contrato del JSON acordado con el profesor."""
from pydantic import BaseModel, ConfigDict, Field, field_validator


class SensorData(BaseModel):
    model_config = ConfigDict(extra="forbid")
    deviceId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:-]+$")
    temperatura: float = Field(strict=True, allow_inf_nan=False)
    humedad: float = Field(strict=True, ge=0, le=100, allow_inf_nan=False)
    nivelAgua: int = Field(strict=True, ge=0, le=4)

    @field_validator("temperatura", "humedad")
    @classmethod
    def dos_decimales(cls, valor):
        if valor != round(valor, 2):
            raise ValueError("Se admiten hasta dos decimales")
        return valor
