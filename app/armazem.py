"""Gravação dos arquivos do sistema (XML, assinaturas, recibos, anexos)."""
import re
from datetime import datetime
from pathlib import Path
from typing import Literal

Categoria = Literal["xml", "assinaturas", "recibos", "anexos"]
CATEGORIAS = ("xml", "assinaturas", "recibos", "anexos")


class Armazem:
    def __init__(self, base: Path):
        self.base = Path(base)

    @staticmethod
    def _sanitizar(nome: str) -> str:
        nome = Path(nome.replace("\\", "/")).name
        nome = re.sub(r"[^A-Za-z0-9._-]", "_", nome).lstrip(".")
        return nome or "arquivo"

    def salvar(self, categoria: Categoria, nome: str, conteudo: bytes, quando: datetime) -> str:
        if categoria not in CATEGORIAS:
            raise ValueError(categoria)
        pasta_rel = f"{categoria}/{quando:%Y}/{quando:%m}"
        pasta = self.base / pasta_rel
        pasta.mkdir(parents=True, exist_ok=True)
        nome = self._sanitizar(nome)
        raiz, ext = (nome.rsplit(".", 1) + [""])[:2] if "." in nome else (nome, "")
        candidato, n = nome, 0
        while (pasta / candidato).exists():
            n += 1
            candidato = f"{raiz}-{n}.{ext}" if ext else f"{raiz}-{n}"
        (pasta / candidato).write_bytes(conteudo)
        return f"{pasta_rel}/{candidato}"

    def caminho_absoluto(self, rel: str) -> Path:
        destino = (self.base / rel).resolve()
        if not destino.is_relative_to(self.base.resolve()):
            raise ValueError("caminho fora do armazém")
        return destino

    def abrir(self, rel: str) -> bytes:
        return self.caminho_absoluto(rel).read_bytes()
