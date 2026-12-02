import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app.main import criar_app

ISBN = "9780980200447"


class BibliotecaTest(unittest.TestCase):
    def setUp(self):
        pasta = self.enterContext(tempfile.TemporaryDirectory())
        self.banco = Path(pasta) / "biblioteca.sqlite3"
        self.client = self.enterContext(TestClient(criar_app(self.banco)))

    def resposta_catalogo(self, status=200, dados=None):
        return httpx.Response(
            status,
            json=dados,
            request=httpx.Request("GET", "https://openlibrary.org/api/books"),
        )

    def test_cadastro_persistencia_listagem_e_remocao(self):
        resposta_catalogo = self.resposta_catalogo(dados={
            f"ISBN:{ISBN}": {
                "title": "Slow Reading",
                "authors": [{"name": "John Miedema"}],
                "cover": {"medium": "https://covers.openlibrary.org/exemplo.jpg"},
                "publishers": [{"name": "Editora"}],
            }
        })
        with patch("app.catalogo.httpx.get", return_value=resposta_catalogo) as consulta:
            resposta = self.client.post("/livros", json={
                "isbn": "0-9802004-4-X", "nota": 9, "comentario": "Gostei."
            })
            self.assertEqual(resposta.status_code, 201)
            livro = resposta.json()
            self.assertEqual(livro, {
                "isbn": ISBN, "titulo": "Slow Reading", "autores": ["John Miedema"],
                "capa": "https://covers.openlibrary.org/exemplo.jpg",
                "nota": 9, "comentario": "Gostei.",
            })
            self.assertEqual(consulta.call_args.kwargs["params"]["bibkeys"], f"ISBN:{ISBN}")
            self.assertEqual(consulta.call_args.kwargs["timeout"], 5.0)
            self.assertEqual(self.client.post("/livros", json={"isbn": ISBN}).status_code, 409)
            consulta.assert_called_once()

        with TestClient(criar_app(self.banco)) as novo_cliente:
            self.assertEqual(novo_cliente.get("/livros").json(), [livro])
            self.assertEqual(novo_cliente.delete(f"/livros/{ISBN}").status_code, 204)
            self.assertEqual(novo_cliente.delete(f"/livros/{ISBN}").status_code, 404)
            self.assertEqual(novo_cliente.get("/livros").json(), [])

    def test_rejeita_dados_invalidos(self):
        for dados in ({"isbn": "123"}, {"isbn": ISBN, "nota": 11}, {"isbn": 123}):
            with self.subTest(dados=dados):
                self.assertEqual(self.client.post("/livros", json=dados).status_code, 400)

    def test_isbn_ausente_no_catalogo(self):
        for status in (200, 404):
            with self.subTest(status=status):
                with patch("app.catalogo.httpx.get", return_value=self.resposta_catalogo(status, {})):
                    self.assertEqual(self.client.post("/livros", json={"isbn": ISBN}).status_code, 404)
        self.assertEqual(self.client.get("/livros").json(), [])

    def test_catalogo_indisponivel_ou_resposta_invalida(self):
        respostas = (self.resposta_catalogo(503), self.resposta_catalogo(dados=[]))
        for resposta in respostas:
            with self.subTest(resposta=resposta):
                with patch("app.catalogo.httpx.get", return_value=resposta):
                    self.assertEqual(self.client.post("/livros", json={"isbn": ISBN}).status_code, 502)
        self.assertEqual(self.client.get("/livros").json(), [])

    def test_timeout(self):
        with patch("app.catalogo.httpx.get", side_effect=httpx.ReadTimeout("demorou")):
            resposta = self.client.post("/livros", json={"isbn": ISBN})
        self.assertEqual(resposta.status_code, 502)
        self.assertIn("demorou", resposta.json()["detail"])
        self.assertEqual(self.client.get("/livros").json(), [])
