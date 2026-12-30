import pandas as pd
from agente.config import Config
from agente.dados import gerar_sintetico, descartar_vela_aberta
from agente.estado import calcular_features
from agente.backtest import rodar_backtest

CFG = Config(treino_velas=600, teste_velas=200, horizonte=12, janela_percentil=500,
             arquivo_kill_switch="__arquivo_que_nao_existe__")


def test_features_identicas_com_ou_sem_futuro():
    df = gerar_sintetico(3000, seed=1)
    k = 2000
    pd.testing.assert_frame_equal(calcular_features(df.iloc[:k], CFG),
                                  calcular_features(df, CFG).iloc[:k])


def test_futuro_envenenado_nao_muda_o_passado():
    """Multiplica todos os preços a partir da vela k por 3. Se a curva de patrimônio
    ANTES de k mudar, existe vazamento do futuro em algum ponto do pipeline."""
    df = gerar_sintetico(2500, seed=2)
    k = 1800
    env = df.copy()
    env.loc[k:, ["open", "high", "low", "close"]] *= 3.0
    a, b = rodar_backtest(df, CFG).curva, rodar_backtest(env, CFG).curva
    corte = int(df["timestamp"].iloc[k])
    pd.testing.assert_frame_equal(a[a.ts < corte].reset_index(drop=True),
                                  b[b.ts < corte].reset_index(drop=True))


def test_vela_aberta_e_descartada():
    df = gerar_sintetico(10, seed=3)
    agora = int(df["timestamp"].iloc[-1]) + 1_000        # última vela ainda não fechou
    assert len(descartar_vela_aberta(df, 3_600_000, agora)) == 9
