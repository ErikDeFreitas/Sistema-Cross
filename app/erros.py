"""Erros de negócio: a mensagem é o texto mostrado ao usuário."""


class ErroNegocio(Exception):
    @property
    def mensagem(self) -> str:
        return str(self)


class ChaveInvalida(ErroNegocio):
    pass


class XMLInvalido(ErroNegocio):
    pass
