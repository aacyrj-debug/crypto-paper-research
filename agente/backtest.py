"""Backtest walk-forward orientado a eventos. Decide no FECHAMENTO da vela t,
executa na ABERTURA da vela t+1. Calibrador re-treinado a cada janela, com purga."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .config import Config
from .estado import calcular_features
from .estrategia import serie_sinais, ajustar_por_regime, decidir, limiar_custo
from .gate import passa_gate
from .risco import CamadaRisco
from .execucao import Carteira
from .metricas import calcular_metricas


@dataclass
class ResultadoBacktest:
    curva: pd.DataFrame
    previsoes: pd.DataFrame
    trades: pd.DataFrame
    metricas: dict


def rotulo_futuro(feats: pd.DataFrame, h: int) -> pd.Series:
    """ATENÇÃO: olha o FUTURO. Só pode ser usado como rótulo de treino com purga
    (linhas cujo horizonte termina antes da decisão) ou para avaliar depois."""
    return feats["close"].shift(-h) / feats["close"] - 1


def rodar_backtest(df: pd.DataFrame, cfg: Config) -> ResultadoBacktest:
    feats = calcular_features(df, cfg)
    linhas = feats.to_dict("records")
    sinais, regimes = serie_sinais(linhas)
    rot = rotulo_futuro(feats, cfg.horizonte).to_numpy()
    limiar = limiar_custo(cfg)
    carteira = Carteira(caixa=cfg.capital_inicial)
    risco = CamadaRisco(cfg, cfg.capital_inicial)
    curva, prevs = [], []
    n, inicio = len(linhas), cfg.treino_velas
    if n <= inicio + 1:
        raise ValueError("Dados insuficientes para a janela de treino.")
    while inicio < n - 1:
        a, b = inicio - cfg.treino_velas, inicio - cfg.horizonte   # PURGA: rótulo termina antes de 'inicio'
        cal = ajustar_por_regime(sinais[a:b], regimes[a:b], rot[a:b], limiar)
        fim = min(inicio + cfg.teste_velas, n - 1)
        for i in range(inicio, fim):
            l, prox = linhas[i], linhas[i + 1]
            ts_dec = int(l["disponivel_em"])
            pat = carteira.patrimonio(l["close"])
            risco.atualizar(ts_dec, pat)
            d = decidir(l, cal, risco.risk_state(pat), cfg)
            alvo = d.fracao_sugerida if passa_gate(d, cfg) else 0.0
            aprovado, motivo = risco.aprovar(alvo, pat, ts_dec, ts_dec)
            carteira.rebalancear(aprovado, prox["open"], int(prox["timestamp"]), cfg)
            curva.append({"ts": int(prox["timestamp"]), "preco": prox["close"], "preco_abertura": prox["open"],
                          "patrimonio": carteira.patrimonio(prox["close"]),
                          "exposto": carteira.qtd > 0, "regime": d.regime.value,
                          "gate": alvo > 0, "motivo_risco": motivo})
            y = rot[i]                            # avaliação posterior, nunca usada na decisão
            prevs.append({"ts_decisao": ts_dec, "p_alta": d.confidence,
                          "resultado": float(y > limiar) if np.isfinite(y) else np.nan,
                          "regime": d.regime.value, "direcao": d.direction,
                          "setup_quality": d.setup_quality})
        inicio = fim
    curva_df = pd.DataFrame(curva)
    return ResultadoBacktest(curva_df, pd.DataFrame(prevs), pd.DataFrame(carteira.trades),
                             calcular_metricas(curva_df, cfg, carteira.taxas_pagas))
