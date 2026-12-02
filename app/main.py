import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import catalogo
from .banco import Biblioteca

logger = logging.getLogger(__name__)


class Cadastro(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    isbn: str
    nota: float | None = Field(default=None, ge=0, le=10)
    comentario: str = Field(default="", max_length=500)


class Livro(Cadastro):
    titulo: str
    autores: list[str]
    capa: str | None


def normalizar_isbn(valor: str) -> str:
    isbn = re.sub(r"[\s-]", "", valor).upper()
    if re.fullmatch(r"[0-9]{9}[0-9X]", isbn):
        digitos = [10 if letra == "X" else int(letra) for letra in isbn]
        if sum((10 - indice) * digito for indice, digito in enumerate(digitos)) % 11 == 0:
            base = "978" + isbn[:9]
            return base + str(digito_isbn13(base))
    elif re.fullmatch(r"97[89][0-9]{10}", isbn):
        if int(isbn[-1]) == digito_isbn13(isbn[:-1]):
            return isbn
    raise HTTPException(400, "Informe um ISBN-10 ou ISBN-13 válido.")


def digito_isbn13(base: str) -> int:
    soma = sum(int(digito) * (1 if indice % 2 == 0 else 3) for indice, digito in enumerate(base))
    return -soma % 10


def criar_app(caminho_banco: Path = Path("data/biblioteca.sqlite3")) -> FastAPI:
    biblioteca = Biblioteca(caminho_banco)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        biblioteca.inicializar()
        yield

    app = FastAPI(title="Biblioteca Pessoal", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def tratar_validacao(request: Request, erro: RequestValidationError):
        return JSONResponse(
            status_code=400,
            content={"detail": "Envie um ISBN em texto, nota de 0 a 10 e comentário de até 500 caracteres. Nota e comentário são opcionais."},
        )

    @app.exception_handler(Exception)
    async def tratar_erro_interno(request: Request, erro: Exception):
        logger.error("Erro interno ao atender %s", request.url.path, exc_info=erro)
        return JSONResponse(status_code=500, content={"detail": "Erro interno. Tente novamente."})

    @app.get("/livros", response_model=list[Livro])
    def listar():
        return biblioteca.listar()

    @app.post("/livros", response_model=Livro, status_code=201)
    def cadastrar(cadastro: Cadastro):
        isbn = normalizar_isbn(cadastro.isbn)
        if biblioteca.existe(isbn):
            raise HTTPException(409, "Esse ISBN já está na biblioteca.")
        try:
            dados = catalogo.buscar_livro(isbn)
        except catalogo.LivroNaoEncontrado as erro:
            raise HTTPException(404, "ISBN não encontrado na Open Library.") from erro
        except catalogo.CatalogoIndisponivel as erro:
            raise HTTPException(502, "A Open Library está indisponível ou demorou a responder. Tente novamente.") from erro

        livro = {
            **dados,
            "isbn": isbn,
            "nota": cadastro.nota,
            "comentario": cadastro.comentario.strip(),
        }
        if not biblioteca.cadastrar(livro):
            raise HTTPException(409, "Esse ISBN já está na biblioteca.")
        return livro

    @app.delete("/livros/{isbn}", status_code=204)
    def remover(isbn: str):
        if not biblioteca.remover(normalizar_isbn(isbn)):
            raise HTTPException(404, "Livro não encontrado na biblioteca.")
        return Response(status_code=204)

    return app


app = criar_app()
