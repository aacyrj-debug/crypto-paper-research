"""Gate em código: a decisão só vira intenção de posição se TODAS as condições valerem."""
from .config import Config
from .schema import Decisao


def passa_gate(d: Decisao, cfg: Config) -> bool:
    return (d.direction != "neutral"
            and d.setup_quality >= cfg.qualidade_min
            and d.confidence > cfg.confianca_min        # estritamente maior
            and d.risk_state == "safe")
