# Base de Conhecimento

Base de conhecimento full-text com **Streamlit** (frontend), **FastAPI** (backend) e **Elasticsearch 8.x**, orquestrados via **Docker Compose**.

## Stack

| Serviço       | Tecnologia                | Porta  |
|---------------|---------------------------|--------|
| `elasticsearch` | Elasticsearch 8.13.0      | `9200` |
| `api`         | FastAPI + Uvicorn         | `8000` |
| `frontend`    | Streamlit                 | `8501` |

Todos os serviços rodam na rede interna `base-conhecimento`.

## Como rodar

```bash
docker compose up --build
```

Acessos:

- Frontend (Streamlit): http://localhost:8501
- API (Swagger): http://localhost:8000/docs
- Elasticsearch: http://localhost:9200

> O backend aguarda o Elasticsearch ficar disponível (retry com backoff) e cria o
> índice `conhecimentos_gerais` automaticamente no startup.

## Endpoints da API

### Conhecimentos
- `POST   /conhecimentos` — cria documento `{ "titulo", "corpo" }`
- `GET    /conhecimentos` — lista todos
- `GET    /conhecimentos/busca?termo=` — busca full-text em `titulo` e `corpo`
- `GET    /conhecimentos/{id}` — busca por ID
- `PUT    /conhecimentos/{id}` — atualiza `{ "titulo", "corpo" }`
- `DELETE /conhecimentos/{id}` — remove por ID

### Índices
- `GET    /indices` — lista índices (nome, nº docs, mappings)
- `POST   /indices` — cria índice `{ "nome", "campos": [{ "nome", "tipo" }] }`
- `DELETE /indices/{nome}` — remove índice

## Estrutura

```
.
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── main.py
│   ├── es_client.py
│   ├── requirements.txt
│   └── routes/
│       ├── __init__.py
│       ├── indices.py
│       └── conhecimentos.py
└── frontend/
    ├── Dockerfile
    ├── app.py
    ├── api_client.py
    ├── requirements.txt
    └── pages/
        ├── 1_conhecimentos_gerais.py
        └── 9_admin.py
```

## Observação sobre o host do ES

A variável `ES_HOST=http://elastic:9200` resolve via um **alias de rede** (`elastic`)
configurado no serviço `elasticsearch` no `docker-compose.yml`.
