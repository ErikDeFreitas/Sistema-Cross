"""Atualização do SistemaCross.exe pelas Releases do GitHub (repositório público, sem token).

Fluxo: o Admin pede a atualização -> o sistema copia o banco, baixa o exe novo como
SistemaCross.novo.exe, confere o SHA-256 publicado na Release e encerra com CODIGO_ATUALIZAR.
O supervisor (processo que a tarefa agendada inicia) troca os arquivos e sobe a versão nova;
se ela não responder, volta para SistemaCross.anterior.exe.
"""
import hashlib
import os
import re
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

import httpx

from app.erros import ErroNegocio

REPO = "ErikDeFreitas/Sistema-Cross"
URL_ULTIMA = f"https://api.github.com/repos/{REPO}/releases/latest"
PREFIXO_DOWNLOAD = f"https://github.com/{REPO}/releases/download/"
NOME_EXE = "SistemaCross.exe"
NOME_SHA = "SistemaCross.exe.sha256"
NOME_NOVO = "SistemaCross.novo.exe"
NOME_ANTERIOR = "SistemaCross.anterior.exe"
CODIGO_ATUALIZAR = 75
CODIGO_PORTA_OCUPADA = 76


def _encerrar_para_atualizar() -> None:
    """Padrão (sem servidor): encerra logo depois de a resposta sair. O servidor troca por um encerramento
    suave, que termina os acessos em andamento antes de fechar."""
    threading.Timer(1.5, os._exit, [CODIGO_ATUALIZAR]).start()


@dataclass
class Atualizador:
    """Presente só quando o sistema roda pelo SistemaCross.exe sob o supervisor."""
    exe: Path
    cliente: Callable[[], httpx.Client] = httpx.Client
    sair: Callable[[], None] = _encerrar_para_atualizar


@dataclass
class Release:
    versao: str
    notas: str
    url_exe: str
    url_sha: str


def versao_tupla(v: str) -> tuple[int, ...] | None:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", (v or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def e_mais_nova(candidata: str, atual: str) -> bool:
    c, a = versao_tupla(candidata), versao_tupla(atual)
    return bool(c and a and c > a)


def buscar_ultima(cliente: httpx.Client) -> Release | None:
    """Última Release com o exe e o .sha256 anexados; None se não houver ou sem internet."""
    try:
        r = cliente.get(URL_ULTIMA, headers={"Accept": "application/vnd.github+json"}, timeout=10)
        if r.status_code != 200:
            return None
        dados = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    versao = versao_tupla(dados.get("tag_name", ""))
    urls = {a.get("name"): a.get("browser_download_url", "") for a in dados.get("assets", [])}
    exe, sha = urls.get(NOME_EXE, ""), urls.get(NOME_SHA, "")
    if not versao or not exe.startswith(PREFIXO_DOWNLOAD) or not sha.startswith(PREFIXO_DOWNLOAD):
        return None
    return Release(".".join(map(str, versao)), dados.get("body") or "", exe, sha)


def baixar(cliente: httpx.Client, release: Release, destino: Path) -> Path:
    """Baixa o exe para `destino` só se o SHA-256 conferir com o publicado."""
    try:
        sha = cliente.get(release.url_sha, follow_redirects=True, timeout=30)
        exe = cliente.get(release.url_exe, follow_redirects=True, timeout=300)
        sha.raise_for_status()
        exe.raise_for_status()
    except httpx.HTTPError:
        raise ErroNegocio("Não foi possível baixar a versão nova. Verifique a internet e tente de novo.")
    esperado = sha.text.strip().split()[0].lower() if sha.text.strip() else ""
    if hashlib.sha256(exe.content).hexdigest() != esperado:
        raise ErroNegocio("O arquivo baixado não passou na conferência (SHA-256). Nada foi alterado.")
    if not exe.content.startswith(b"MZ"):
        raise ErroNegocio("O arquivo baixado não é um programa do Windows. Nada foi alterado.")
    destino = Path(destino)
    temp = destino.with_suffix(".baixando")
    temp.write_bytes(exe.content)
    temp.replace(destino)
    return destino


def copiar_banco(db_path: Path, pasta: Path, agora: datetime) -> Path:
    """Cópia consistente do banco (API de backup do SQLite) antes de atualizar."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"cross-{agora:%Y%m%d-%H%M%S}.sqlite3"
    origem = sqlite3.connect(db_path)
    copia = sqlite3.connect(destino)
    try:
        origem.backup(copia)
    finally:
        copia.close()
        origem.close()
    return destino


def _tirar_do_caminho(arquivo: Path) -> None:
    """Apaga o arquivo; se ele estiver em uso (o supervisor roda dele), só renomeia para antigo-*."""
    try:
        arquivo.unlink(missing_ok=True)
    except PermissionError:
        arquivo.replace(arquivo.with_name(f"SistemaCross.antigo-{time.time_ns()}.exe"))


def limpar_antigos(exe: Path) -> None:
    """Apaga as sobras antigo-*.exe que não estão mais em uso."""
    for velho in Path(exe).parent.glob("SistemaCross.antigo-*.exe"):
        try:
            velho.unlink()
        except OSError:
            pass


def trocar(exe: Path) -> None:
    """SistemaCross.exe -> anterior; SistemaCross.novo.exe -> SistemaCross.exe."""
    anterior, novo = exe.with_name(NOME_ANTERIOR), exe.with_name(NOME_NOVO)
    _tirar_do_caminho(anterior)
    exe.replace(anterior)
    novo.replace(exe)


def desfazer(exe: Path) -> None:
    """Volta o SistemaCross.anterior.exe para o lugar do exe."""
    falhou = exe.with_name("SistemaCross.falhou.exe")
    _tirar_do_caminho(falhou)
    if exe.exists():
        exe.replace(falhou)
    exe.with_name(NOME_ANTERIOR).replace(exe)


def supervisionar(exe: Path, iniciar: Callable, saudavel: Callable, pausa: Callable = lambda: time.sleep(5),
                  ciclos: int | None = None, registrar: Callable[[str], None] = lambda m: None,
                  pausa_longa: Callable = lambda: time.sleep(60)) -> None:
    """Mantém o sistema rodando; troca o exe quando ele pede atualização e volta se a nova falhar."""
    exe = Path(exe)
    limpar_antigos(exe)
    proc = iniciar(exe)
    n = 0
    while ciclos is None or n < ciclos:
        n += 1
        codigo = proc.wait()
        if codigo == CODIGO_ATUALIZAR and exe.with_name(NOME_NOVO).exists():
            try:
                trocar(exe)
            except OSError as e:
                registrar(f"Atualização cancelada: não foi possível trocar o exe ({e}). Seguindo na versão atual.")
                exe.with_name(NOME_NOVO).unlink(missing_ok=True)
                proc = iniciar(exe)
                continue
            registrar("Versão nova instalada; iniciando.")
            proc = iniciar(exe)
            if saudavel(proc):
                registrar("Versão nova respondeu; atualização concluída.")
            else:
                proc.kill()
                proc.wait()
                try:
                    desfazer(exe)
                    registrar("Versão nova não respondeu; voltou para a versão anterior.")
                except OSError as e:
                    registrar(f"Versão nova não respondeu e não foi possível voltar ({e}); "
                              f"copie {NOME_ANTERIOR} por cima de {NOME_EXE}.")
                proc = iniciar(exe)
        elif codigo == CODIGO_PORTA_OCUPADA:
            registrar("A porta do sistema está ocupada por outro programa (outro Sistema Cross aberto?). "
                      "Tentando de novo em 1 minuto.")
            pausa_longa()
            proc = iniciar(exe)
        else:
            registrar(f"Sistema parou (código {codigo}); reiniciando.")
            pausa()
            proc = iniciar(exe)
