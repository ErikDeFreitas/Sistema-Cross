import pytest

from app.chave import calcular_dv, dados_da_chave, formatar_chave, normalizar_chave, validar_chave
from app.erros import ChaveInvalida

BASE43 = "3526111122233300018155001000012345100000001"  # 35|2611|11222333000181|55|001|000012345|1|00000001


def chave_valida():
    return BASE43 + "8"


def test_normaliza_espacos_quebras_e_prefixo():
    c = chave_valida()
    assert normalizar_chave(f"  NFe{c[:20]} {c[20:]}\r\n") == c


def test_dv_regra_mod11():
    assert calcular_dv("0" * 43) == 0
    assert calcular_dv("1" * 43) == 2
    assert calcular_dv(BASE43) == 8


def test_tamanho_errado():
    with pytest.raises(ChaveInvalida, match="Chave inválida: deve ter 44 dígitos."):
        validar_chave("123")


def test_dv_errado():
    c = chave_valida()
    errada = c[:43] + str((int(c[43]) + 1) % 10)
    with pytest.raises(ChaveInvalida, match="Chave inválida: dígito verificador não confere."):
        validar_chave(errada)


def test_dados_da_chave():
    d = dados_da_chave(chave_valida())
    assert d.uf == "35" and d.ano_mes == "2611" and d.cnpj_emitente == "11222333000181"
    assert d.modelo == "55" and d.serie == 1 and d.numero == 12345


def test_formatar():
    assert formatar_chave(chave_valida()).count(" ") == 10
