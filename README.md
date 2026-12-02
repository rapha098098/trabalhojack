# Biblioteca Pessoal

Projeto Trabalho Jack. API REST em Python com FastAPI que cadastra livros pelo ISBN.
No cadastro, a [Open Library](https://openlibrary.org/dev/docs/api/books) fornece título, autores e capa.
A API combina esses campos com a nota e o comentário do usuário e salva o resultado em SQLite.

## Instalação e execução

Requisito: Python 3.11 ou superior. No Windows, se necessário, substitua `python` por `py`.

```sh
git clone https://github.com/rapha098098/trabalhojack.git
cd trabalhojack
python -m venv .venv
```

Ative o ambiente com `source .venv/bin/activate` no Linux/macOS ou com
`.venv\Scripts\Activate.ps1` no PowerShell. Depois execute:

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Abra [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) para executar as rotas na interface do Swagger.
O banco `data/biblioteca.sqlite3` é criado automaticamente. A consulta externa usa internet e dispensa token.
A listagem e a remoção consultam somente o banco local.

## Contrato da API

| Método e rota | Entrada | Sucesso | Erros previstos |
|---|---|---|---|
| `GET /livros` | Nenhuma | `200` com a lista de livros | `500` em erro interno |
| `POST /livros` | JSON com `isbn`, `nota` e `comentario` | `201` com o livro criado | `400` dados inválidos, `404` ISBN ausente, `409` duplicado, `502` falha externa |
| `DELETE /livros/{isbn}` | ISBN na URL | `204` sem corpo | `400` ISBN inválido, `404` livro ausente no banco |

Informe `isbn` em texto. ISBN-10 e ISBN-13 aceitam espaços e hífens e são armazenados como
ISBN-13. A nota é opcional, de 0 a 10, e o comentário é opcional, com até 500 caracteres.
A API devolve erros em JSON no formato `{"detail": "Mensagem do erro."}`.

Exemplo de cadastro em `POST /livros`:

```json
{
  "isbn": "9780980200447",
  "nota": 9,
  "comentario": "Leitura recomendada."
}
```

A resposta inclui `isbn`, `titulo`, `autores`, `capa`, `nota` e `comentario`.
Se a capa estiver ausente no catálogo, o campo é `null`. Para remover o exemplo, use
`DELETE /livros/9780980200447`. A coleção [requisicoes.http](requisicoes.http)
inclui exemplos de cadastro, listagem, remoção, ISBN inválido e duplicado.
No VS Code, execute a coleção com a extensão REST Client ou repita as chamadas no Swagger.

## Testes

```sh
python -m unittest discover -s tests -v
```

Os testes simulam o serviço externo e usam um banco temporário. Eles cobrem cadastro, persistência
entre inicializações, remoção, duplicidade, dados inválidos, ISBN ausente, falha externa e timeout.

## Divisão proposta para a dupla

| Papel | Arquivos e responsabilidades |
|---|---|
| A — Core e Arquitetura | `app/main.py` e README. Configuração, rotas, validação de ISBN, regras de negócio e tratamento de erros. |
| B — Integração e Dados | `app/catalogo.py` e `app/banco.py`. Cliente HTTP, timeout de 5 segundos, seleção dos campos externos e persistência em SQLite. |

Para a demonstração, cadastrem um livro no Swagger, mostrem quais campos vieram da Open Library
e quais foram enviados pelo usuário, listem o livro e removam o cadastro. Ambos devem saber
explicar o caminho da requisição até o banco e o que causa os erros `404` e `502`.
