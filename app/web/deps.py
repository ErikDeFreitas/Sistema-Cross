"""Dependências compartilhadas (conexão por requisição e armazém)."""
from fastapi import Request

from app.db import conectar


def get_conn(request: Request):
    conn = conectar(request.app.state.config.db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_armazem(request: Request):
    return request.app.state.armazem
