"""Kelly fracionário com teto duplo: no máximo 1/4 de Kelly e no máximo 'teto' do patrimônio."""
import math


def kelly_fracionario(p: float, b: float, fracao: float = 0.25, teto: float = 0.5) -> float:
    if not (math.isfinite(p) and math.isfinite(b)) or b <= 0 or not 0 <= p <= 1:
        return 0.0
    fracao = min(fracao, 0.25)                   # trava redundante de propósito
    f_cheio = p - (1 - p) / b                    # Kelly clássico: p - q/b
    return float(min(max(f_cheio, 0.0) * fracao, teto))
