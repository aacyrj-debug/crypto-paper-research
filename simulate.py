from agente.config import Config
from agente.dados import gerar_sintetico
from agente.backtest import rodar_backtest
def main():
    cfg = Config(treino_velas=600, teste_velas=200, horizonte=12, janela_percentil=500)
    result = rodar_backtest(gerar_sintetico(3000), cfg)
    print("SYNTHETIC ONLY", len(result.curva), len(result.previsoes), len(result.trades))
if __name__ == "__main__":
    main()
