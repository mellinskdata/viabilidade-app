import io

import pytest
from core import FinancialEngine, ProjectAnalyzer
from reports import generate_pdf_buffer
from utils import parse_brl


def data(months=12, revenue=1000, cost=300, extra=None):
    d = {"nome": "Teste", "investimento": 1000.0, "tma_anual": 0.12,
         "dados_mensais": [{"receita": revenue, "custo": cost} for _ in range(months)]}
    if extra:
        d.update(extra)
    return d


def test_cash_flows_ignore_removed_pro_labore_and_average_options():
    engine = ProjectAnalyzer(data(2, 1000, 300, {"pro_labore": 9999, "mode": "average", "receita_media": 99999}))
    assert engine.generate_cash_flows() == [-1000, 700, 700]
    assert engine.generate_cash_flows(0.9) == [-1000, 600, 600]


def test_payback_discounted_uses_time_value_of_money():
    pb = FinancialEngine.calc_discounted_payback(0.1, [-100, 60, 60])
    assert pb == pytest.approx(1 + (100 - 60 / 1.1) / (60 / 1.1**2))
    assert FinancialEngine.calc_discounted_payback(0.1, [-100, 10, 10]) is None
    assert FinancialEngine.calc_discounted_payback(0, [-100, 100]) == pytest.approx(1)


def test_indicators_only_monthly_tir_and_no_simple_payback():
    results = ProjectAnalyzer(data()).analyze()
    assert "payback_simples" not in results["base"]
    assert "tir_a" not in results["base"]
    assert "tirm_a" not in results["base"]
    assert results["base"]["tirm_m"] is not None
    assert "tipo" not in results and "pl_solicitado" not in results


def test_no_return_project_and_pdf():
    results = ProjectAnalyzer(data(3, revenue=0, cost=400)).analyze()
    assert results["base"]["tir_m"] is None
    assert results["base"]["payback_descontado"] is None
    assert results["risco_classificacao"] == "INDEFINIDO"
    pdf = generate_pdf_buffer(results).getvalue()
    assert pdf[:4] == b"%PDF"
    assert len(pdf) > 1000


def test_months_and_pdf_dynamic():
    results = ProjectAnalyzer(data(24)).analyze()
    assert len(results["base"]["cfs"]) == 25
    assert len(results["dados_mensais"]) == 24
    assert generate_pdf_buffer(results).getvalue().startswith(b"%PDF")


def test_risk_bands_are_compatible_with_diagram():
    for angle, expected in [(30, "BAIXO"), (45, "MÉDIO BAIXO"), (60, "MÉDIO ALTO"), (61, "ALTO")]:
        assert ProjectAnalyzer.classify_risk(angle) == expected


def test_interface_sem_dados_de_exemplo_e_taxas_apenas_mensais():
    from pathlib import Path
    source = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
    assert "Carregar dados de exemplo" not in source
    assert "carregar_exemplo" not in source
    assert "TIR anual" not in source
    assert "TIRM anual" not in source
    assert 'st.metric("TIR mensal", format_pct(res["base"]["tir_m"]))' in source
    assert 'st.metric("TIRM mensal", format_pct(res["base"]["tirm_m"]))' in source
    assert "st.dialog" in source


@pytest.mark.parametrize("entrada", [
    "40000", "40000,00", "40.000,00", "40.000", "40000.00",
    "R$ 40.000,00", "40,000.00", 40000
])
def test_valores_investimento_inicial_equivalentes(entrada):
    assert parse_brl(entrada) == pytest.approx(40000.0)


def test_pdf_contem_ajuda_e_taxas_mensais_sem_angulo():
    fitz = pytest.importorskip("fitz")
    result = ProjectAnalyzer({
        "nome": "Projeto Exemplo", "investimento": 40000, "tma_anual": .15,
        "dados_mensais": [{"receita": 10000, "custo": 4000} for _ in range(12)],
    }).analyze()
    pdf = fitz.open(stream=generate_pdf_buffer(result).getvalue(), filetype="pdf")
    text = "\n".join(page.get_text() for page in pdf)
    for expected in (
        "R$ 40.000,00", "R$ 26.804,46", "TIR mensal",
        "TIRM mensal", "10,45%", "5,59%",
        "92,06%", "6,98 meses", "GUIA DOS INDICADORES", "?",
    ):
        assert expected in text, expected
    assert "TIR anual" not in text
    assert "TIRM anual" not in text
    assert "229,53%" not in text
    assert "92,06%" not in text
    assert "ângulo" not in text.lower()
    assert "segundo os critérios do aplicativo" not in text.lower()
    assert "pró-labore" not in text.lower()
    assert sum(len(page.get_links()) for page in pdf) >= 8