"""Motor de estado DETERMINÍSTICO e CAUSAL: a linha t só usa velas <= t."""
import numpy as np
import pandas as pd
from .config import Config, TF_MS, PERIODOS_ANO


def calcular_features(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    d = df.copy().reset_index(drop=True)
    n = cfg.janela_tendencia
    ret = np.log(d["close"]).diff()
    d["ret"] = ret
    # Volatilidade realizada anualizada (janela móvel: só passado)
    d["vol_real"] = ret.rolling(cfg.janela_vol).std() * np.sqrt(PERIODOS_ANO[cfg.timeframe])
    # Tendência: distância até a média exponencial (adjust=False => recursiva, causal)
    ema = d["close"].ewm(span=n, adjust=False).mean()
    d["tendencia"] = d["close"] / ema - 1
    # Momentum padronizado: soma dos retornos / desvio esperado
    d["momentum_z"] = ret.rolling(n).sum() / (ret.rolling(n).std() * np.sqrt(n))
    # Desvio do preço em relação à média curta (para reversão à média)
    media = d["close"].rolling(cfg.janela_vol).mean()
    d["desvio_z"] = (d["close"] - media) / d["close"].rolling(cfg.janela_vol).std()
    # Eficiência de Kaufman: 1 = tendência limpa, 0 = vai-e-volta
    d["eficiencia"] = d["close"].diff(n).abs() / d["close"].diff().abs().rolling(n).sum()
    # Queda desde o pico (cummax só olha para trás)
    d["queda_do_pico"] = d["close"] / d["close"].cummax() - 1
    d["ret_24"] = d["close"].pct_change(24)
    # Percentil da vol atual frente aos últimos ~90 dias
    d["vol_pct"] = d["vol_real"].rolling(cfg.janela_percentil,
                                         min_periods=cfg.janela_vol * 10).rank(pct=True)
    # Timestamp causal: a informação da vela t só EXISTE quando ela fecha
    d["disponivel_em"] = d["timestamp"] + TF_MS[cfg.timeframe]
    return d
