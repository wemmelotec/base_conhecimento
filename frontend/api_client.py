"""
api_client.py — Cliente HTTP que o frontend usa para falar com a API.

O que faz no projeto:
    Concentra todas as chamadas HTTP do Streamlit para o backend FastAPI. As
    páginas do frontend NÃO montam URLs nem fazem requests diretamente; elas
    chamam funções daqui (ex.: listar_conhecimentos()), mantendo as telas limpas.

Equivalente Java:
    Faz o papel de um "stub"/cliente de serviço remoto — como uma interface
    @Remote de EJB acessada pelo cliente, ou um client JAX-RS/Feign que encapsula
    as chamadas REST. Cada função aqui é o análogo de um método desse client que
    dispara uma chamada de rede e devolve o resultado já desserializado.

    A biblioteca `requests` é o cliente HTTP (≈ HttpClient do Java / o
    javax.ws.rs.client.Client do JAX-RS).

Depende de:
    - variável de ambiente API_URL (endereço do backend)
    - biblioteca `requests`
É usado por:
    - frontend/app.py e as páginas em frontend/pages/*
"""

import os

import requests  # cliente HTTP de terceiros (≈ HttpClient). Vem do requirements.txt.

# API_URL — base do backend. os.getenv com fallback para localhost (uso fora do
# Docker). No compose, API_URL é injetada como http://api:8000.
# ≈ System.getenv("API_URL") com default; no Java EE seria um @ConfigProperty.
API_URL = os.getenv("API_URL", "http://localhost:8000")

# TIMEOUT — tempo máximo (segundos) de espera por resposta de cada request.
# Boa prática para não travar a UI indefinidamente. ≈ connect/read timeout do
# HttpClient. Constante em MAIÚSCULAS por convenção (≈ static final int).
TIMEOUT = 15


def _url(path: str) -> str:
    """
    Monta a URL completa concatenando a base (API_URL) com o caminho.

    Função auxiliar privada (prefixo "_" = uso interno do módulo).

    Equivalente Java: um método utilitário privado, tipo
    `private String url(String path) { return API_URL + path; }`.

    Args:
        path (str): caminho relativo do endpoint (ex.: "/conhecimentos").

    Returns:
        str: a URL absoluta (ex.: "http://api:8000/conhecimentos").
            A f-string f"{API_URL}{path}" é interpolação ≈ String.format.
    """
    return f"{API_URL}{path}"


# ---------------------------------------------------------------- Conhecimentos
def listar_conhecimentos():
    """
    GET /conhecimentos — lista todos os conhecimentos.

    Equivalente Java: um método do client remoto que faz GET e devolve a coleção
    desserializada (≈ resource.path("/conhecimentos").request().get()).

    Args:
        Nenhum.

    Returns:
        list[dict]: lista de conhecimentos (JSON já convertido em objetos Python
            por r.json()). ≈ List<Map<String,Object>>.

    Raises:
        requests.HTTPError: se a resposta vier com status de erro (4xx/5xx),
            disparada por raise_for_status(). ≈ uma WebApplicationException no
            lado cliente ao receber status de erro.
    """
    r = requests.get(_url("/conhecimentos"), timeout=TIMEOUT)
    # raise_for_status() lança exceção se o status HTTP for de erro (>=400).
    # É o "fail-fast" do request. ≈ checar response.getStatus() e lançar.
    r.raise_for_status()
    # r.json() desserializa o corpo JSON em estruturas Python (dict/list).
    # ≈ desserializar com Jackson/JSON-B para Map/List.
    return r.json()


def buscar_conhecimentos(termo: str):
    """
    GET /conhecimentos/busca?termo=... — busca full-text.

    Args:
        termo (str): texto a buscar; vai como query string via `params=`.
            `params={"termo": termo}` monta ?termo=... (a lib cuida do encode).
            ≈ target.queryParam("termo", termo) no client JAX-RS.

    Returns:
        list[dict]: resultados da busca.

    Raises:
        requests.HTTPError: em status de erro HTTP.
    """
    r = requests.get(_url("/conhecimentos/busca"), params={"termo": termo}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def obter_conhecimento(id: str):
    """
    GET /conhecimentos/{id} — obtém um conhecimento por id.

    Args:
        id (str): identificador do documento. É interpolado na URL via f-string.

    Returns:
        dict: o conhecimento correspondente.

    Raises:
        requests.HTTPError: em status de erro (ex.: 404 se não existir).
    """
    r = requests.get(_url(f"/conhecimentos/{id}"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def criar_conhecimento(titulo: str, corpo: str):
    """
    POST /conhecimentos — cria um conhecimento.

    Args:
        titulo (str): título do conhecimento.
        corpo (str): conteúdo do conhecimento.

    Returns:
        dict: o conhecimento criado (com id e criado_em).

    Raises:
        requests.HTTPError: em status de erro HTTP.

    Observação:
        `json={...}` serializa o dict para JSON e já define o Content-Type
        application/json. ≈ enviar Entity.json(dto) no client JAX-RS.
    """
    r = requests.post(_url("/conhecimentos"), json={"titulo": titulo, "corpo": corpo}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def atualizar_conhecimento(id: str, titulo: str, corpo: str):
    """
    PUT /conhecimentos/{id} — atualiza um conhecimento.

    Args:
        id (str): id do conhecimento a atualizar (vai na URL).
        titulo (str): novo título.
        corpo (str): novo conteúdo.

    Returns:
        dict: o conhecimento já atualizado.

    Raises:
        requests.HTTPError: em status de erro (ex.: 404 se não existir).
    """
    r = requests.put(_url(f"/conhecimentos/{id}"), json={"titulo": titulo, "corpo": corpo}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def deletar_conhecimento(id: str):
    """
    DELETE /conhecimentos/{id} — remove um conhecimento.

    Args:
        id (str): id do conhecimento a remover.

    Returns:
        dict: confirmação da remoção (ex.: {"id": ..., "deletado": True}).

    Raises:
        requests.HTTPError: em status de erro (ex.: 404 se não existir).
    """
    r = requests.delete(_url(f"/conhecimentos/{id}"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


# --------------------------------------------------------------------- Índices
def listar_indices():
    """
    GET /indices — lista os índices do Elasticsearch.

    Returns:
        list[dict]: índices com nome, contagem de docs e mappings.

    Raises:
        requests.HTTPError: em status de erro HTTP.
    """
    r = requests.get(_url("/indices"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def criar_indice(nome: str, campos: list):
    """
    POST /indices — cria um índice.

    Args:
        nome (str): nome do índice.
        campos (list): lista de dicts no formato [{"nome": str, "tipo": str}, ...].
            `list` é a List do Python (aqui, ≈ List<Map<String,String>>).

    Returns:
        dict: confirmação da criação.

    Raises:
        requests.HTTPError: em status de erro (ex.: 409 se já existir).
    """
    r = requests.post(_url("/indices"), json={"nome": nome, "campos": campos}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def deletar_indice(nome: str):
    """
    DELETE /indices/{nome} — remove um índice.

    Args:
        nome (str): nome do índice a remover.

    Returns:
        dict: confirmação da remoção.

    Raises:
        requests.HTTPError: em status de erro (ex.: 404 se não existir).
    """
    r = requests.delete(_url(f"/indices/{nome}"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()
