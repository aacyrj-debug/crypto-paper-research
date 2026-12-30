"""Offline-only subset of original synthetic fixtures."""
import numpy as np
import pandas as pd

def descartar_vela_aberta(df: pd.DataFrame, tf_ms: int, agora_ms: int) -> pd.DataFrame:
    """A última vela devolvida pela corretora costuma estar AINDA ABERTA.
    Usá-la é lookahead disfarçado: o 'close' dela ainda vai mudar."""
    return df[df["timestamp"] + tf_ms <= agora_ms].reset_index(drop=True)

def gerar_sintetico(n: int = 24 * 600, seed: int = 42,
                    inicio_ms: int = 1_672_531_200_000, tf_ms: int = 3_600_000) -> pd.DataFrame:
    """Preços FALSOS com troca de regimes, para testar offline. Não representam o mercado."""
    rng = np.random.default_rng(seed)
    regimes = [(0.0004, 0.006), (-0.0004, 0.008), (0.0, 0.004), (-0.002, 0.02)]
    rets = []
    while len(rets) < n:
        mu, sig = regimes[rng.choice(4, p=[0.35, 0.30, 0.30, 0.05])]
        rets.extend(rng.normal(mu, sig, int(rng.integers(150, 800))))
    rets = np.array(rets[:n])
    close = 30_000 * np.exp(np.cumsum(rets))
    open_ = np.r_[30_000.0, close[:-1]]
    amp = np.abs(rng.normal(0, 0.003, n))
    return pd.DataFrame({
        "timestamp": inicio_ms + np.arange(n, dtype=np.int64) * tf_ms,
        "open": open_, "high": np.maximum(open_, close) * (1 + amp),
        "low": np.minimum(open_, close) * (1 - amp), "close": close,
        "volume": rng.lognormal(3, 0.5, n)})
