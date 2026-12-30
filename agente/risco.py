"""Camada de risco DETERMINÍSTICA. Não recebe nada do modelo além da fração pedida,
e sempre pode reduzi-la a zero. Ordem das checagens: kill switch PRIMEIRO."""
import math
import os
from dataclasses import dataclass, field
from .config import Config, TF_MS

DIA_MS = 86_400_000


@dataclass
class CamadaRisco:
    cfg: Config
    patrimonio_inicial: float
    pico: float = field(init=False)
    inicio_dia: float = field(init=False)
    dia: int = field(init=False, default=-1)
    travado: bool = field(init=False, default=False)
    motivo_trava: str = field(init=False, default="")

    def __post_init__(self):
        self.pico = self.inicio_dia = self.patrimonio_inicial

    def atualizar(self, ts_ms: int, patrimonio: float) -> None:
        dia = ts_ms // DIA_MS
        if dia != self.dia:                       # virada de dia (UTC)
            self.dia, self.inicio_dia = dia, patrimonio
        self.pico = max(self.pico, patrimonio)
        if not self.travado and self.drawdown(patrimonio) >= self.cfg.drawdown_max:
            self.travado = True                   # trava PERMANENTE: só um humano destrava
            self.motivo_trava = f"drawdown {self.drawdown(patrimonio):.1%}"

    def drawdown(self, pat: float) -> float:
        return 1 - pat / self.pico

    def perda_diaria(self, pat: float) -> float:
        return 1 - pat / self.inicio_dia

    def risk_state(self, pat: float) -> str:
        dd, pdia = self.drawdown(pat), self.perda_diaria(pat)
        if self.travado or dd >= 0.8 * self.cfg.drawdown_max or pdia >= 0.8 * self.cfg.perda_diaria_max:
            return "reduce"
        if dd >= 0.5 * self.cfg.drawdown_max or pdia >= 0.5 * self.cfg.perda_diaria_max:
            return "near_limit"
        return "safe"

    def kill_switch_ativo(self) -> bool:
        return self.travado or os.path.exists(self.cfg.arquivo_kill_switch)

    def aprovar(self, fracao_alvo: float, patrimonio: float,
                ultimo_dado_ms: int, agora_ms: int) -> tuple[float, str]:
        if self.kill_switch_ativo():
            return 0.0, "kill_switch"
        if self.drawdown(patrimonio) >= self.cfg.drawdown_max:
            return 0.0, "drawdown_max"
        if self.perda_diaria(patrimonio) >= self.cfg.perda_diaria_max:
            return 0.0, "perda_diaria"
        if (agora_ms - ultimo_dado_ms) / TF_MS[self.cfg.timeframe] > self.cfg.dados_max_atraso_velas:
            return 0.0, "dados_atrasados"
        if not math.isfinite(fracao_alvo) or fracao_alvo < 0:
            return 0.0, "fracao_invalida"
        return min(fracao_alvo, self.cfg.posicao_max), "ok"

    def como_dict(self) -> dict:
        return {k: getattr(self, k) for k in ("pico", "inicio_dia", "dia", "travado", "motivo_trava")}

    def restaurar(self, d: dict) -> None:
        for k, v in d.items():
            setattr(self, k, v)
