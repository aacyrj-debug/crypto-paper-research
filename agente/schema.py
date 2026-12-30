"""Schema de decisão tipado. Imutável e sem campos extras: nada 'escapa' do contrato."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .regime import Regime


class Decisao(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    timestamp: int
    regime: Regime
    direction: Literal["long", "short", "neutral"]
    setup_quality: int = Field(ge=0, le=3)
    confidence: float = Field(ge=0.0, le=1.0)    # probabilidade CALIBRADA, não "fala" de modelo
    risk_state: Literal["safe", "near_limit", "reduce"]
    fracao_sugerida: float = Field(ge=0.0, le=1.0)
    motivo: str
