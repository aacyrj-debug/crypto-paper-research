"""Estratégia de exemplo: segue tendência no regime trending, compra quedas no mean_reverting.
A 'confiança' é a taxa de acerto HISTÓRICA da faixa de sinal, medida só no passado."""
from dataclasses import dataclass
import numpy as np
from .config import Config
from .regime import Regime, detectar_regime
from .schema import Decisao
from .kelly import kelly_fracionario


def sinal_bruto(linha: dict, regime: Regime) -> float:
    if regime == Regime.TRENDING:
        v = linha.get("momentum_z")
    elif regime == Regime.MEAN_REVERTING:
        v = -linha["desvio_z"] if linha.get("desvio_z") is not None else None
    else:
        return 0.0                               # high_vol e crisis: fica de fora
    return float(v) if v is not None and np.isfinite(v) else 0.0


def serie_sinais(linhas: list[dict]):
    regimes = [detectar_regime(l) for l in linhas]
    sinais = np.array([sinal_bruto(l, r) for l, r in zip(linhas, regimes)])
    return sinais, np.array([r.value for r in regimes])


def limiar_custo(cfg: Config) -> float:
    """Retorno mínimo para cobrir ida e volta: taxas + slippage + meio spread, duas vezes."""
    return 2 * (cfg.taxa + (cfg.slippage_bps + cfg.spread_bps_estimado / 2) / 1e4)


@dataclass
class Calibrador:
    limites: np.ndarray
    p_alta: np.ndarray
    payoff: np.ndarray
    contagem: np.ndarray
    base: float

    @classmethod
    def ajustar(cls, sinais, rotulos, limiar, n_bins=5, minimo=200):
        s, r = np.asarray(sinais, float), np.asarray(rotulos, float)
        ok = np.isfinite(s) & np.isfinite(r)
        base = float(np.mean(r[ok] > limiar)) if ok.any() else 0.5
        ok &= s != 0
        s, r = s[ok], r[ok]
        if len(s) < minimo:                      # pouca evidência => sem opinião
            return cls(np.array([]), np.array([base]), np.array([1.0]), np.array([0]), base)
        limites = np.unique(np.quantile(s, np.linspace(0, 1, n_bins + 1)[1:-1]))
        idx = np.digitize(s, limites)
        p, b, c = [], [], []
        for k in range(len(limites) + 1):
            rk = r[idx == k]
            ganhos = rk[rk > limiar] - limiar
            perdas = limiar - rk[rk <= limiar]
            p.append((len(ganhos) + 1) / (len(rk) + 2))      # suavização de Laplace
            b.append(ganhos.mean() / perdas.mean()
                     if len(ganhos) and len(perdas) and perdas.mean() > 0 else 1.0)
            c.append(len(rk))
        return cls(limites, np.array(p), np.array(b), np.array(c), base)

    def prever(self, sinal: float):
        if not np.isfinite(sinal) or sinal == 0 or len(self.limites) == 0:
            return self.base, 1.0, 0
        k = int(np.digitize([sinal], self.limites)[0])
        return float(self.p_alta[k]), float(self.payoff[k]), int(self.contagem[k])


def ajustar_por_regime(sinais, regimes, rotulos, limiar) -> dict:
    """Um calibrador por regime: o sinal de tendência e o de reversão não se misturam."""
    return {rg.value: Calibrador.ajustar(sinais[regimes == rg.value],
                                         rotulos[regimes == rg.value], limiar)
            for rg in Regime}


def decidir(linha: dict, cal: dict, risk_state: str, cfg: Config,
            extras: dict | None = None) -> Decisao:
    regime = detectar_regime(linha, extras)
    s = sinal_bruto(linha, regime)
    c = cal[regime.value]
    p, b, n = c.prever(s)
    direcao = "long" if (s != 0 and p > 0.5) else "neutral"   # spot: sem venda a descoberto
    q = 0
    if regime in (Regime.TRENDING, Regime.MEAN_REVERTING) and s != 0:
        q += 1                                    # regime operável
        q += int(n >= 30)                         # faixa de sinal com amostra mínima
        q += int(p > c.base + 0.03)               # faixa melhor que a taxa-base
    f = kelly_fracionario(p, b, cfg.fracao_kelly, cfg.posicao_max) if direcao == "long" else 0.0
    return Decisao(timestamp=int(linha["disponivel_em"]), regime=regime, direction=direcao,
                   setup_quality=q, confidence=round(min(max(p, 0.0), 1.0), 4),
                   risk_state=risk_state, fracao_sugerida=f,
                   motivo=f"sinal={s:.2f} n_faixa={n} payoff={b:.2f}")
