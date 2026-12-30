"""Calibração: Brier score, Brier de referência (taxa-base), skill score e curva de calibração."""
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss


def avaliar_calibracao(p, y, n_bins: int = 10, arquivo_png: str | None = None) -> dict:
    p, y = np.asarray(p, float), np.asarray(y, float)
    ok = np.isfinite(p) & np.isfinite(y)
    p, y = p[ok], y[ok].astype(int)
    brier = brier_score_loss(y, p)
    ref = brier_score_loss(y, np.full_like(p, y.mean()))   # "sempre chutar a taxa-base"
    frac_pos, media_prev = calibration_curve(y, p, n_bins=n_bins, strategy="quantile")
    if arquivo_png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(5, 5))
        plt.plot([0, 1], [0, 1], "--", label="calibração perfeita")
        plt.plot(media_prev, frac_pos, "o-", label="modelo")
        plt.xlabel("probabilidade prevista"); plt.ylabel("frequência observada")
        plt.legend(); plt.tight_layout(); plt.savefig(arquivo_png); plt.close()
    return {"n": int(len(y)), "brier": float(brier), "brier_referencia": float(ref),
            "brier_skill": float(1 - brier / ref) if ref > 0 else float("nan"),
            "taxa_base": float(y.mean()),
            "curva": [(float(a), float(b)) for a, b in zip(np.round(media_prev, 3), np.round(frac_pos, 3))]}
