"""Funções de entrada e formatação para valores monetários brasileiros."""
import re


def parse_brl(value_str) -> float:
    """Converte 40000, 40000,00, 40.000 e 40.000,00 para 40000.0.

    Aceita também números com decimal em ponto (40000.00) e notação
    anglo-saxã com separadores de milhar/decimal (40,000.00).
    """
    if value_str is None or str(value_str).strip() == "":
        return 0.0
    if isinstance(value_str, (int, float)):
        return float(value_str)

    clean_str = re.sub(r"[^\d.,\-]", "", str(value_str))
    if not clean_str or clean_str == "-":
        return 0.0

    if "," in clean_str and "." in clean_str:
        # O separador decimal é o último dos dois encontrados.
        if clean_str.rfind(",") > clean_str.rfind("."):
            clean_str = clean_str.replace(".", "").replace(",", ".")
        else:
            clean_str = clean_str.replace(",", "")
    elif "," in clean_str:
        clean_str = clean_str.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", clean_str):
        # 40.000 é quarenta mil, não quarenta reais.
        clean_str = clean_str.replace(".", "")

    try:
        return float(clean_str)
    except ValueError:
        return 0.0


def format_brl(value: float) -> str:
    """Formata float para R$ brasileiro."""
    if value is None:
        return "N/A"
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_pct(value: float) -> str:
    """Formata float para porcentagem brasileira."""
    if value is None:
        return "N/A"
    return f"{value * 100:,.2f}%".replace(".", ",")
