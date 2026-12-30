"""Métricas de desempenho e comparação contra buy-and-hold."""
import numpy as np
import pandas as pd
from .config import Config, PERIODOS_ANO


def resumo_serie(curva: pd.Series, per_ano: int, initial_capital=None) -> dict:
    if initial_capital is not None:
        curva = pd.concat([pd.Series([initial_capital]), curva.reset_index(drop=True)], ignore_index=True)
    r = curva.pct_change().dropna()
    total = curva.iloc[-1] / curva.iloc[0] - 1
    anos = len(r) / per_ano
    dp = r.std()
    desvio_neg = np.sqrt((np.minimum(r, 0) ** 2).mean())
    return {
        "retorno_total": float(total),
        "cagr": float((1 + total) ** (1 / anos) - 1) if anos > 0 and total > -1 else float("nan"),
        "sharpe": float(r.mean() / dp * np.sqrt(per_ano)) if dp > 0 else 0.0,
        "sortino": float(r.mean() / desvio_neg * np.sqrt(per_ano)) if desvio_neg > 0 else 0.0,
        "drawdown_max": float((curva / curva.cummax() - 1).min()),
    }


def retornos_operacoes(curva: pd.Series, exposto: pd.Series) -> np.ndarray:
    """Uma 'operação' = bloco contínuo com posição. Retorno = patrimônio pós-saída / pré-entrada."""
    v, e, ops, i = curva.to_numpy(), exposto.to_numpy(bool), [], 0
    while i < len(v):
        if e[i]:
            j = i
            while j + 1 < len(v) and e[j + 1]:
                j += 1
            ini = v[i - 1] if i > 0 else v[i]
            fim = v[j + 1] if j + 1 < len(v) else v[j]
            ops.append(fim / ini - 1)
            i = j + 1
        else:
            i += 1
    return np.array(ops)


def calcular_metricas(curva_df: pd.DataFrame, cfg: Config, taxas_pagas: float = 0.0) -> dict:
    per_ano = PERIODOS_ANO[cfg.timeframe]
    est = resumo_serie(curva_df["patrimonio"], per_ano, cfg.capital_inicial)
    ops = retornos_operacoes(curva_df["patrimonio"], curva_df["exposto"])
    est.update({"n_operacoes": int(len(ops)),
                "win_rate": float((ops > 0).mean()) if len(ops) else float("nan"),
                "exposicao_media": float(curva_df["exposto"].mean()),
                "taxas_pagas": float(taxas_pagas)})
    # New review implementation: single buy executed at first simulated open,
    # including fee, half-spread and slippage. Valuation is marked to market
    # at each close, not forcibly liquidated at the terminal date.
    execution_cost = (cfg.slippage_bps + cfg.spread_bps_estimado / 2) / 1e4
    units = cfg.capital_inicial / (curva_df["preco_abertura"].iloc[0] * (1 + execution_cost) * (1 + cfg.taxa))
    bh = curva_df["preco"] * units
    return {"estrategia": est, "buy_and_hold": resumo_serie(bh, per_ano, cfg.capital_inicial)}
