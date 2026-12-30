import math
import pandas as pd
import pytest
from agente.config import Config
from agente.metricas import calcular_metricas

@pytest.mark.parametrize("kw", [
 {"posicao_max":.8},{"taxa":-.1},{"slippage_bps":-2},{"capital_inicial":-100},
 {"fracao_kelly":-.1},{"horizonte":0},{"treino_velas":1},{"drawdown_max":2},
 {"capital_inicial":float("nan")},{"spread_bps_estimado":float("inf")}])
def test_invalid_parameters(kw):
    with pytest.raises(ValueError):
        Config(**kw)

def test_reference_commission_is_not_cancelled_by_normalization():
    df=pd.DataFrame({"patrimonio":[10000,10000],"exposto":[False,False],
                     "preco":[100,100],"preco_abertura":[100,100]})
    cfg=Config(taxa=.01,slippage_bps=10,spread_bps_estimado=10)
    metrics=calcular_metricas(df,cfg)
    expected=1/((1+.0015)*(1+.01))-1
    assert math.isclose(metrics["buy_and_hold"]["retorno_total"],expected)
    assert metrics["estrategia"]["retorno_total"]==0
