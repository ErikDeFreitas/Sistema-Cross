"""Chave de acesso da NF-e (44 dígitos)."""
import re
from dataclasses import dataclass
from itertools import cycle

from app.erros import ChaveInvalida


@dataclass(frozen=True)
class DadosChave:
    uf: str
    ano_mes: str
    cnpj_emitente: str
    modelo: str
    serie: int
    numero: int


def normalizar_chave(texto: str) -> str:
    return re.sub(r"\D", "", texto or "")


def calcular_dv(chave43: str) -> int:
    soma = sum(int(d) * p for d, p in zip(reversed(chave43), cycle(range(2, 10))))
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def validar_chave(chave: str) -> None:
    if len(chave) != 44 or not chave.isdigit():
        raise ChaveInvalida("Chave inválida: deve ter 44 dígitos.")
    if calcular_dv(chave[:43]) != int(chave[43]):
        raise ChaveInvalida("Chave inválida: dígito verificador não confere.")


def dados_da_chave(chave: str) -> DadosChave:
    return DadosChave(
        uf=chave[0:2],
        ano_mes=chave[2:6],
        cnpj_emitente=chave[6:20],
        modelo=chave[20:22],
        serie=int(chave[22:25]),
        numero=int(chave[25:34]),
    )


def formatar_chave(chave: str) -> str:
    return " ".join(chave[i : i + 4] for i in range(0, len(chave), 4))
