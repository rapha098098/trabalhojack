import httpx

URL = "https://openlibrary.org/api/books"


class LivroNaoEncontrado(Exception):
    pass


class CatalogoIndisponivel(Exception):
    pass


def buscar_livro(isbn: str) -> dict:
    chave = f"ISBN:{isbn}"
    try:
        resposta = httpx.get(
            URL,
            params={"bibkeys": chave, "format": "json", "jscmd": "data"},
            timeout=5.0,
        )
        if resposta.status_code == 404:
            raise LivroNaoEncontrado
        resposta.raise_for_status()
        dados = resposta.json()
    except (httpx.HTTPError, ValueError) as erro:
        raise CatalogoIndisponivel from erro

    if not isinstance(dados, dict):
        raise CatalogoIndisponivel
    if chave not in dados:
        raise LivroNaoEncontrado

    livro = dados[chave]
    if not isinstance(livro, dict) or not isinstance(livro.get("title"), str) or not livro["title"].strip():
        raise CatalogoIndisponivel

    autores = livro.get("authors", [])
    nomes = [
        autor["name"] for autor in autores
        if isinstance(autor, dict) and isinstance(autor.get("name"), str)
    ] if isinstance(autores, list) else []
    capas = livro.get("cover")
    capa = capas.get("medium") if isinstance(capas, dict) else None
    return {
        "titulo": livro["title"],
        "autores": nomes,
        "capa": capa if isinstance(capa, str) else None,
    }
