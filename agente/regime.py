"""Detector de regime por REGRAS (sem LLM). Limiares são arbitrários e documentados."""
from enum import Enum
import math


class Regime(str, Enum):
    TRENDING = "trending"
    MEAN_REVERTING = "mean_reverting"
    HIGH_VOL = "high_vol"
    CRISIS = "crisis"


NECESSARIAS = ("queda_do_pico", "vol_pct", "ret_24", "eficiencia")


def detectar_regime(linha: dict, extras: dict | None = None) -> Regime:
    # Aquecimento (dados insuficientes): regime conservador => não opera
    if any(linha.get(k) is None or not math.isfinite(linha[k]) for k in NECESSARIAS):
        return Regime.HIGH_VOL
    extras = extras or {}
    if linha["queda_do_pico"] < -0.30 or (linha["vol_pct"] > 0.95 and linha["ret_24"] < -0.08):
        return Regime.CRISIS
    # Contexto externo (opcional, só no paper): funding extremo / liquidez saindo
    f = extras.get("funding")
    if f is not None and abs(f) > 0.001:          # 0,1% por período é extremo
        return Regime.HIGH_VOL
    s = extras.get("var_stablecoins_30d")
    if s is not None and s < -0.03:              # stablecoins caindo >3% em 30 dias
        return Regime.HIGH_VOL
    if linha["vol_pct"] > 0.85:
        return Regime.HIGH_VOL
    if linha["eficiencia"] > 0.30:
        return Regime.TRENDING
    return Regime.MEAN_REVERTING
