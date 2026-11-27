from datetime import datetime


def agora_iso(agora: datetime | None = None) -> str:
    return (agora or datetime.now()).replace(microsecond=0).isoformat(timespec="seconds")


def de_iso(texto: str | None) -> datetime | None:
    if not texto:
        return None
    return datetime.fromisoformat(texto)
