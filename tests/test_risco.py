import math
import sys
import pytest
from pydantic import ValidationError
from agente.config import Config
from agente.risco import CamadaRisco
from agente.kelly import kelly_fracionario
from agente.gate import passa_gate
from agente.schema import Decisao
from agente.regime import Regime

H = 3_600_000
CFG = Config(arquivo_kill_switch="__arquivo_que_nao_existe__")


def nova():
    return CamadaRisco(CFG, 10_000)


def test_drawdown_trava_e_nunca_destrava_sozinho():
    r = nova(); r.atualizar(0, 10_000); r.atualizar(H, 8_400)          # -16%
    assert r.aprovar(0.3, 8_400, H, H) == (0.0, "kill_switch")
    r.atualizar(2 * H, 12_000)                                          # recuperou
    assert r.aprovar(0.3, 12_000, 2 * H, 2 * H)[0] == 0.0


def test_perda_diaria_bloqueia_ate_virar_o_dia():
    r = nova(); r.atualizar(0, 10_000); r.atualizar(H, 9_650)           # -3,5% no dia
    assert r.aprovar(0.3, 9_650, H, H) == (0.0, "perda_diaria")
    amanha = 86_400_000 + H
    r.atualizar(amanha, 9_650)
    assert r.aprovar(0.3, 9_650, amanha, amanha)[0] > 0


def test_kill_switch_por_arquivo(tmp_path):
    arq = tmp_path / "KILL"
    r = CamadaRisco(Config(arquivo_kill_switch=str(arq)), 10_000)
    assert r.aprovar(0.3, 10_000, 0, 0)[0] > 0
    arq.write_text("parar")
    assert r.aprovar(0.3, 10_000, 0, 0) == (0.0, "kill_switch")


def test_posicao_maxima_e_fracoes_invalidas():
    r = nova()
    assert r.aprovar(0.9, 10_000, 0, 0)[0] == CFG.posicao_max
    assert r.aprovar(math.nan, 10_000, 0, 0) == (0.0, "fracao_invalida")
    assert r.aprovar(-0.2, 10_000, 0, 0) == (0.0, "fracao_invalida")


def test_dados_atrasados_bloqueiam():
    assert nova().aprovar(0.3, 10_000, ultimo_dado_ms=0, agora_ms=5 * H) == (0.0, "dados_atrasados")


def test_kelly_teto_de_um_quarto():
    assert kelly_fracionario(0.6, 1.0, 0.25) == pytest.approx(0.05)    # Kelly cheio = 0,20
    assert kelly_fracionario(0.6, 1.0, 1.0) == pytest.approx(0.05)     # pedir mais não adianta
    assert kelly_fracionario(0.4, 1.0) == 0.0                           # sem vantagem => zero
    assert kelly_fracionario(0.99, 10.0, 0.25, teto=0.1) == 0.1
    with pytest.raises(ValueError):
        Config(fracao_kelly=0.5)


def dec(**kw):
    base = dict(timestamp=0, regime=Regime.TRENDING, direction="long", setup_quality=3,
                confidence=0.9, risk_state="safe", fracao_sugerida=0.05, motivo="teste")
    base.update(kw)
    return Decisao(**base)


def test_gate():
    assert passa_gate(dec(), CFG)
    assert not passa_gate(dec(risk_state="near_limit"), CFG)
    assert not passa_gate(dec(setup_quality=1), CFG)
    assert not passa_gate(dec(direction="neutral"), CFG)
    assert not passa_gate(dec(confidence=0.80), Config(confianca_min=0.80))   # estrito


def test_schema_rejeita_lixo():
    with pytest.raises(ValidationError):
        dec(setup_quality=5)
    with pytest.raises(ValidationError):
        dec(campo_extra="x")
    with pytest.raises(ValidationError):
        dec().confidence = 1.0                                          # imutável


def test_llm_fora_do_caminho_de_decisao():
    import agente.backtest, agente.estrategia, agente.risco   # noqa: F401
    assert not any("opcional_claude" in m or m == "anthropic" for m in sys.modules)
