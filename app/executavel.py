"""Ponto de entrada do SistemaCross.exe.

SistemaCross.exe                -> sobe o sistema (cria cross.ini e o banco se faltarem). No exe, sobe
                                   um supervisor que mantém o sistema no ar e faz as atualizações.
SistemaCross.exe init           -> só cria o banco
SistemaCross.exe criar-usuario --login L --nome N --perfil P
SistemaCross.exe redefinir-senha --login L   -> senha nova (ex.: Admin principal esqueceu)
SistemaCross.exe backup         -> copia banco e arquivos para a pasta_backup
SistemaCross.exe instalar       -> (como administrador) agenda tudo e libera o firewall
SistemaCross.exe desinstalar    -> (como administrador) remove o agendamento e a regra
"""
import ctypes
import logging
import os
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import httpx
import uvicorn

from app import atualizacao as A
from app import cli
from app.config import ARQUIVO_INI, Config

TAREFA = "Sistema Cross"
TAREFA_BACKUP = "Sistema Cross - Backup {hora}h"
HORARIOS_BACKUP = ("02:00",)
# Horários de versões anteriores: a instalação apaga essas tarefas para não rodar backup a mais.
HORARIOS_BACKUP_ANTIGOS = ("12:00", "19:00")
REGRA_FIREWALL = "Sistema Cross"
# Ao atualizar: espera a resposta "Atualizando..." sair, e dá até este tempo para terminar o que está em andamento.
ESPERA_RESPOSTA = 1.0
LIMITE_ENCERRAR = 20


def pasta_do_programa() -> Path:
    """Pasta do .exe (ou a pasta atual, rodando pelo Python)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def _e_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except AttributeError:
        return False


def comandos_instalar(exe: Path, cfg: Config) -> list[list[str]]:
    cmds = [["schtasks", "/Create", "/F", "/TN", TAREFA, "/SC", "ONSTART", "/RU", "SYSTEM", "/RL", "HIGHEST",
             "/TR", f'"{exe}" servir']]
    for hora in HORARIOS_BACKUP_ANTIGOS:
        cmds.append(["schtasks", "/Delete", "/F", "/TN", TAREFA_BACKUP.format(hora=hora[:2])])
    if cfg.backup_dir:
        for hora in HORARIOS_BACKUP:
            cmds.append(["schtasks", "/Create", "/F", "/TN", TAREFA_BACKUP.format(hora=hora[:2]), "/SC", "DAILY",
                         "/ST", hora, "/RU", "SYSTEM", "/TR", f'"{exe}" backup'])
    cmds.append(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={REGRA_FIREWALL}"])
    cmds.append(["netsh", "advfirewall", "firewall", "add", "rule", f"name={REGRA_FIREWALL}", "dir=in",
                 "action=allow", "protocol=TCP", f"localport={cfg.porta}", "remoteip=localsubnet"])
    cmds.append(["schtasks", "/Run", "/TN", TAREFA])
    return cmds


def comandos_desinstalar() -> list[list[str]]:
    cmds = [["schtasks", "/End", "/TN", TAREFA], ["schtasks", "/Delete", "/F", "/TN", TAREFA]]
    for hora in HORARIOS_BACKUP + HORARIOS_BACKUP_ANTIGOS:
        cmds.append(["schtasks", "/Delete", "/F", "/TN", TAREFA_BACKUP.format(hora=hora[:2])])
    cmds.append(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={REGRA_FIREWALL}"])
    return cmds


def _executar(cmds: list[list[str]], tolerar: tuple[str, ...] = ()) -> int:
    falhas = 0
    for cmd in cmds:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 and not any(t in cmd for t in tolerar):
            falhas += 1
            print(f"Falhou: {' '.join(cmd)}\n{(r.stdout or '') + (r.stderr or '')}".strip(), file=sys.stderr)
    return 1 if falhas else 0


def _instalar(cfg: Config, desinstalar: bool) -> int:
    if not _e_admin():
        print("Execute como administrador (clique com o botão direito no Prompt de Comando > "
              "Executar como administrador).", file=sys.stderr)
        return 1
    exe = Path(sys.executable).resolve() if getattr(sys, "frozen", False) else Path(sys.argv[0]).resolve()
    if desinstalar:
        _executar(comandos_desinstalar(), tolerar=("/End", "/Delete", "delete"))
        print("Agendamento e regra do firewall removidos. O banco e os arquivos continuam na pasta de dados.")
        return 0
    rc = _executar(comandos_instalar(exe, cfg), tolerar=("delete", "/Delete"))
    if rc == 0:
        print(f"Instalado. O sistema sobe junto com o Windows na porta {cfg.porta}.")
        if not cfg.backup_dir:
            print(f"Backup NÃO agendado: preencha pasta_backup no {ARQUIVO_INI} e rode 'instalar' de novo.")
    return rc


def _configurar_log(cfg: Config) -> None:
    logs = cfg.data_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(logs / "servidor.log", encoding="utf-8"), logging.StreamHandler()],
        force=True)


def _no_exe() -> bool:
    return bool(getattr(sys, "frozen", False))


def abrir_porta(porta: int, tentativas: int = 10, espera: float = 2.0) -> socket.socket:
    """Abre a porta só para este processo: um segundo Sistema Cross na mesma porta não sobe.

    O uvicorn abriria com SO_REUSEADDR, que no Windows deixa dois servidores na mesma porta ao mesmo
    tempo (cada acesso cai em um). Tenta por alguns segundos, porque numa atualização a versão
    anterior pode estar terminando de fechar.
    """
    for n in range(tentativas):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("0.0.0.0", porta))
            return sock
        except OSError:
            sock.close()
            if n == tentativas - 1:
                raise
            time.sleep(espera)
    raise OSError(f"porta {porta} ocupada")


class EncerramentoSuave:
    """Pedido de atualização: o servidor para de aceitar acessos e termina os que estão em andamento."""

    def __init__(self, servidor: uvicorn.Server):
        self.servidor = servidor
        self.pediu = threading.Event()
        self._forcar: threading.Timer | None = None

    def __call__(self) -> None:
        self.pediu.set()
        threading.Timer(ESPERA_RESPOSTA, setattr, [self.servidor, "should_exit", True]).start()
        # Rede de segurança: se algo travar o encerramento, fecha à força.
        self._forcar = threading.Timer(ESPERA_RESPOSTA + LIMITE_ENCERRAR + 5, os._exit, [A.CODIGO_ATUALIZAR])
        self._forcar.daemon = True
        self._forcar.start()

    def concluido(self) -> None:
        if self._forcar is not None:
            self._forcar.cancel()


def servir(cfg: Config, atualizador: A.Atualizador | None = None) -> int:
    from app.web.main import create_app

    _configurar_log(cfg)
    try:
        sock = abrir_porta(cfg.porta)
    except OSError:
        msg = (f"A porta {cfg.porta} já está em uso: outro Sistema Cross (ou outro programa) já está rodando "
               f"nesta máquina. Este não vai subir.")
        logging.getLogger("cross").error(msg)
        return A.CODIGO_PORTA_OCUPADA
    app = create_app(cfg, atualizador)
    servidor = uvicorn.Server(uvicorn.Config(app, log_config=None, timeout_graceful_shutdown=LIMITE_ENCERRAR))
    encerrar = EncerramentoSuave(servidor)
    if atualizador is not None:
        atualizador.sair = encerrar
    print(f"Sistema Cross no ar: http://<ip-desta-maquina>:{cfg.porta}  (feche esta janela para parar)")
    try:
        servidor.run(sockets=[sock])
    finally:
        encerrar.concluido()
    return A.CODIGO_ATUALIZAR if encerrar.pediu.is_set() else 0


def _saudavel(porta: int, espera: float = 90.0):
    def verificar(proc) -> bool:
        limite = time.monotonic() + espera
        while time.monotonic() < limite:
            if proc.poll() is not None:
                return False
            try:
                if httpx.get(f"http://127.0.0.1:{porta}/saude", timeout=2).status_code == 200:
                    return True
            except httpx.HTTPError:
                pass
            time.sleep(2)
        return False

    return verificar


def _travar_supervisor(pasta: Path):
    """Um supervisor por máquina: devolve o arquivo travado, ou None se outro já está rodando."""
    import msvcrt

    trava = open(pasta / "supervisor.trava", "a+")
    try:
        trava.seek(0)
        msvcrt.locking(trava.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        trava.close()
        return None
    return trava


def supervisionar(cfg: Config) -> int:
    exe = Path(sys.executable).resolve()
    logs = cfg.data_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)

    def registrar(msg: str) -> None:
        with open(logs / "supervisor.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")

    trava = _travar_supervisor(logs)
    if trava is None:
        msg = "O Sistema Cross já está rodando nesta máquina; esta cópia não vai subir."
        registrar(msg)
        print(msg)
        time.sleep(10)
        return 1
    registrar(f"Supervisor iniciado ({exe.name}).")
    A.supervisionar(exe, iniciar=lambda caminho: subprocess.Popen([str(caminho), "servir-processo"]),
                    saudavel=_saudavel(cfg.porta), registrar=registrar)
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cfg = Config.do_arquivo(pasta_do_programa())
    cmd = argv[0] if argv else "servir"
    if cmd == "servir":
        return supervisionar(cfg) if _no_exe() else servir(cfg)
    if cmd == "servir-processo":
        return servir(cfg, A.Atualizador(exe=Path(sys.executable).resolve()) if _no_exe() else None)
    if cmd in ("instalar", "desinstalar"):
        return _instalar(cfg, desinstalar=cmd == "desinstalar")
    return cli.main(argv, cfg, prog="SistemaCross.exe")


if __name__ == "__main__":
    sys.exit(main())
