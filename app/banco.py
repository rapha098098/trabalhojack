import json
import sqlite3
from contextlib import closing
from pathlib import Path


class Biblioteca:
    def __init__(self, caminho: Path):
        self.caminho = caminho

    def inicializar(self):
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.caminho)) as conexao, conexao:
            conexao.execute("""
                CREATE TABLE IF NOT EXISTS livros (
                    isbn TEXT PRIMARY KEY,
                    dados TEXT NOT NULL
                )
            """)

    def listar(self) -> list[dict]:
        with closing(sqlite3.connect(self.caminho)) as conexao:
            linhas = conexao.execute("SELECT dados FROM livros ORDER BY rowid").fetchall()
        return [json.loads(linha[0]) for linha in linhas]

    def existe(self, isbn: str) -> bool:
        with closing(sqlite3.connect(self.caminho)) as conexao:
            linha = conexao.execute("SELECT 1 FROM livros WHERE isbn = ?", (isbn,)).fetchone()
        return linha is not None

    def cadastrar(self, livro: dict) -> bool:
        with closing(sqlite3.connect(self.caminho)) as conexao, conexao:
            resultado = conexao.execute(
                "INSERT INTO livros VALUES (?, ?) ON CONFLICT(isbn) DO NOTHING",
                (livro["isbn"], json.dumps(livro, ensure_ascii=False)),
            )
            return resultado.rowcount == 1

    def remover(self, isbn: str) -> bool:
        with closing(sqlite3.connect(self.caminho)) as conexao, conexao:
            resultado = conexao.execute("DELETE FROM livros WHERE isbn = ?", (isbn,))
            return resultado.rowcount == 1
