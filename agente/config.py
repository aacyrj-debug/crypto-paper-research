"""Configuração central. TUDO aqui é SIMULAÇÃO: não existe campo para chave de API
e não existe nenhuma função que envie ordens a uma corretora."""
from dataclasses import dataclass
import math

TF_MS = {"15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
PERIODOS_ANO = {"15m": 35_040, "1h": 8_760, "4h": 2_190, "1d": 365}


@dataclass(frozen=True)
class Config:
    # --- Mercado (somente dados públicos) ---
    exchange: str = "okx"            # a Binance costuma bloquear servidores do Google (erro 451)
    simbolo: str = "BTC/USDT"
    timeframe: str = "1h"
    # --- Conta simulada e custos ---
    capital_inicial: float = 10_000.0
    taxa: float = 0.001              # 0,1% por lado (tarifa spot padrão)
    slippage_bps: float = 5.0        # 5 pontos-base de escorregamento por execução
    spread_bps_estimado: float = 2.0 # spread estimado (no paper usamos o spread real do livro)
    # --- Janelas do motor de estado ---
    janela_vol: int = 24
    janela_tendencia: int = 72
    janela_percentil: int = 24 * 90
    # --- Previsão e walk-forward ---
    horizonte: int = 24              # previsão: "o preço sobe mais que os custos em 24 velas?"
    treino_velas: int = 24 * 120
    teste_velas: int = 24 * 30
    # --- Gate ---
    qualidade_min: int = 2
    confianca_min: float = 0.55      # 0,80 só faz sentido com confiança INFLADA
    # --- Dimensionamento ---
    fracao_kelly: float = 0.25       # teto rígido: 1/4 de Kelly
    posicao_max: float = 0.50        # nunca mais que 50% do patrimônio em BTC
    # --- Risco (não pode ser sobreposto pela estratégia) ---
    drawdown_max: float = 0.15
    perda_diaria_max: float = 0.03
    dados_max_atraso_velas: int = 2
    arquivo_kill_switch: str = "KILL_SWITCH"   # crie este arquivo para zerar tudo
    usar_contexto_externo: bool = False        # funding/stablecoins nas regras (só no paper)

    def __post_init__(self):
        if self.timeframe not in TF_MS:
            raise ValueError("unsupported timeframe")
        for key in ("capital_inicial", "taxa", "slippage_bps", "spread_bps_estimado",
                    "fracao_kelly", "posicao_max", "confianca_min",
                    "drawdown_max", "perda_diaria_max"):
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{key}: expected a finite numeric value")
        if self.capital_inicial <= 0: raise ValueError("capital must be positive")
        if not 0 <= self.taxa < 1: raise ValueError("fee must be in [0, 1)")
        if min(self.slippage_bps, self.spread_bps_estimado) < 0 or self.slippage_bps + self.spread_bps_estimado / 2 >= 10000:
            raise ValueError("invalid execution cost")
        if not 0 <= self.fracao_kelly <= .25: raise ValueError("Kelly fraction out of bounds")
        if not 0 < self.posicao_max <= .5: raise ValueError("position must be in (0, 50%]")
        if not 0 <= self.confianca_min <= 1: raise ValueError("confidence outside [0,1]")
        if not 0 < self.perda_diaria_max <= self.drawdown_max <= 1: raise ValueError("risk limits invalid")
        for key in ("janela_vol", "janela_tendencia", "janela_percentil", "horizonte",
                    "treino_velas", "teste_velas", "dados_max_atraso_velas", "qualidade_min"):
            value = getattr(self, key)
            if type(value) is not int or value < (0 if key in ("qualidade_min", "dados_max_atraso_velas") else 1):
                raise ValueError(f"{key}: invalid integer")
        if self.janela_vol < 2 or self.janela_tendencia < 2 or self.janela_percentil < self.janela_vol*10:
            raise ValueError("indicator windows insufficient")
        if self.treino_velas <= self.horizonte or not 0 <= self.qualidade_min <= 3:
            raise ValueError("training horizon or quality invalid")
