# License scope and attribution

The project owner, Acyr Jader Dias Correia, has authorized MIT for the original project-owned research code and tests listed below, developed and adapted with AI assistance. This grant does not extend to external packages, market data, exchange software, accounts, credentials or any third-party source material.

- `agente/__init__.py`
- `agente/backtest.py`
- `agente/calibracao.py`
- `agente/config.py`
- `agente/dados.py`
- `agente/estado.py`
- `agente/estrategia.py`
- `agente/execucao.py`
- `agente/gate.py`
- `agente/kelly.py`
- `agente/metricas.py`
- `agente/regime.py`
- `agente/risco.py`
- `agente/schema.py`
- `simulate.py`
- `tests/conftest.py`
- `tests/test_lookahead.py`
- `tests/test_release_additions.py`
- `tests/test_risco.py`

The dependencies named in requirements.txt are external, not vendored. Refer to their upstream licenses and documentation: [NumPy](https://numpy.org/), [pandas](https://pandas.pydata.org/), [Pydantic](https://docs.pydantic.dev/), [pytest](https://docs.pytest.org/), [scikit-learn](https://scikit-learn.org/), and [Matplotlib](https://matplotlib.org/). No historical market dataset is bundled. The simulated price series are generated in memory, are fictitious and confer no real-market claim. No historical third-party material has been relicensed.
