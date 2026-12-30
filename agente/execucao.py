"""Simulador de execução: preenche ao preço de referência +/- slippage e meio spread, cobra taxa.
Spot, sem alavancagem, sem venda a descoberto. NÃO envia nada a nenhuma corretora."""
from dataclasses import dataclass, field
from .config import Config


@dataclass
class Carteira:
    caixa: float
    qtd: float = 0.0
    taxas_pagas: float = 0.0
    trades: list = field(default_factory=list)

    def patrimonio(self, preco: float) -> float:
        return self.caixa + self.qtd * preco

    def rebalancear(self, fracao_alvo: float, preco_ref: float, ts: int, cfg: Config,
                    spread_bps: float | None = None, min_mudanca: float = 0.02):
        pat = self.patrimonio(preco_ref)
        delta = fracao_alvo * pat / preco_ref - self.qtd
        if abs(delta) < 1e-12:
            return None
        if fracao_alvo > 0 and abs(delta * preco_ref) < min_mudanca * pat:
            return None                           # evita girar a carteira por migalhas
        spread = cfg.spread_bps_estimado if spread_bps is None else spread_bps
        custo = (cfg.slippage_bps + spread / 2) / 1e4
        if delta > 0:
            preco = preco_ref * (1 + custo)
            delta = min(delta, self.caixa / (preco * (1 + cfg.taxa)))
            taxa = delta * preco * cfg.taxa
            self.caixa -= delta * preco + taxa
        else:
            preco = preco_ref * (1 - custo)
            taxa = -delta * preco * cfg.taxa
            self.caixa += -delta * preco - taxa
        self.qtd += delta
        self.taxas_pagas += taxa
        t = {"ts": ts, "lado": "compra" if delta > 0 else "venda",
             "qtd": abs(delta), "preco": preco, "taxa": taxa}
        self.trades.append(t)
        return t
