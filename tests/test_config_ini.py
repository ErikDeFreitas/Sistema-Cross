"""Configuração pelo arquivo cross.ini (usado pelo executável)."""
import pytest

from app.config import ARQUIVO_INI, Config


def test_cria_ini_com_padroes(tmp_path):
    cfg = Config.do_arquivo(tmp_path)
    assert (tmp_path / ARQUIVO_INI).exists()
    assert cfg.data_dir == tmp_path / "dados"
    assert cfg.backup_dir is None
    assert cfg.porta == 8000
    assert len(cfg.secret_key) >= 40


def test_chave_gerada_fica_gravada(tmp_path):
    primeira = Config.do_arquivo(tmp_path).secret_key
    assert Config.do_arquivo(tmp_path).secret_key == primeira


def test_le_valores_do_ini(tmp_path):
    dados, backup = tmp_path / "d", tmp_path / "b"
    (tmp_path / ARQUIVO_INI).write_text(
        f"[sistema]\npasta_dados = {dados}\npasta_backup = {backup}\nporta = 8080\nchave_secreta = abc\n",
        encoding="utf-8")
    cfg = Config.do_arquivo(tmp_path)
    assert (cfg.data_dir, cfg.backup_dir, cfg.porta, cfg.secret_key) == (dados, backup, 8080, "abc")


def test_valor_com_porcentagem_e_lido_literalmente(tmp_path):
    (tmp_path / ARQUIVO_INI).write_text(
        "[sistema]\npasta_dados = dados\nporta = 8000\nchave_secreta = a%b\n", encoding="utf-8")
    assert Config.do_arquivo(tmp_path).secret_key == "a%b"


def test_caminho_relativo_e_resolvido_na_pasta_do_ini(tmp_path):
    (tmp_path / ARQUIVO_INI).write_text(
        "[sistema]\npasta_dados = base\npasta_backup = copias\nporta = 8000\nchave_secreta = x\n", encoding="utf-8")
    cfg = Config.do_arquivo(tmp_path)
    assert cfg.data_dir == tmp_path / "base"
    assert cfg.backup_dir == tmp_path / "copias"


def test_chave_vazia_e_gerada_e_gravada_sem_perder_comentarios(tmp_path):
    ini = tmp_path / ARQUIVO_INI
    ini.write_text("[sistema]\n; comentario\npasta_dados = dados\nporta = 8000\nchave_secreta =\n", encoding="utf-8")
    cfg = Config.do_arquivo(tmp_path)
    texto = ini.read_text(encoding="utf-8")
    assert len(cfg.secret_key) >= 40
    assert cfg.secret_key in texto
    assert "; comentario" in texto


def test_ini_salvo_pelo_bloco_de_notas_com_bom(tmp_path):
    (tmp_path / ARQUIVO_INI).write_bytes(
        "﻿[sistema]\npasta_dados = dados\nporta = 8000\nchave_secreta = abc\n".encode("utf-8"))
    assert Config.do_arquivo(tmp_path).secret_key == "abc"


def test_ini_rejeita_pasta_de_dados_no_onedrive(tmp_path):
    (tmp_path / ARQUIVO_INI).write_text(
        "[sistema]\npasta_dados = OneDrive - TCM\\dados\nporta = 8000\nchave_secreta = x\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="OneDrive"):
        Config.do_arquivo(tmp_path)


@pytest.mark.parametrize("porta", ["abc", "0", "70000"])
def test_porta_invalida(tmp_path, porta):
    (tmp_path / ARQUIVO_INI).write_text(
        f"[sistema]\npasta_dados = dados\nporta = {porta}\nchave_secreta = x\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="porta"):
        Config.do_arquivo(tmp_path)
