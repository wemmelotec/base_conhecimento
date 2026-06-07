"""
routes/conhecimentos.py — Endpoints REST (CRUD + busca) dos conhecimentos.

O que faz no projeto:
    Expõe a API HTTP para criar, listar, buscar (full-text), obter por id,
    atualizar e deletar documentos no índice "conhecimentos_gerais" do
    Elasticsearch. É o coração funcional da aplicação.

Equivalente Java:
    O módulo inteiro equivale a um JAX-RS Resource @Path("/conhecimentos")
    (ou um Servlet com esse mapeamento). Cada função decorada abaixo é um método
    @GET/@POST/@PUT/@DELETE. As chamadas ao `es` (cliente) fazem o papel do
    acesso ao banco — pense em es.index/search/get/update/delete como as
    operações de um DAO/Repository sobre o ES, no lugar de SQL via JDBC/JPA.

Depende de:
    - es_client.get_client() (a "conexão" com o ES)
    - FastAPI (APIRouter, HTTPException, Query) e Pydantic (BaseModel)
    - datetime (para carimbar a data de criação)
É usado por:
    - main.py (inclui este router)
    - frontend/api_client.py (consome estas rotas via HTTP)
"""

# datetime/timezone: data e hora com fuso. ≈ java.time.OffsetDateTime/Instant.
from datetime import datetime, timezone

# Query: descreve um parâmetro de query string (?termo=...) e suas regras.
# ≈ @QueryParam("termo") do JAX-RS (ou @RequestParam do Spring).
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from es_client import get_client

# router com prefixo /conhecimentos — todas as rotas aqui começam por ele.
router = APIRouter(prefix="/conhecimentos", tags=["conhecimentos"])

# INDICE — nome do índice (≈ tabela) onde os conhecimentos são gravados.
# Constante de módulo em MAIÚSCULAS por convenção (PEP 8), igual ao costume Java
# de `static final String INDICE`. Python não tem `final`; é só convenção.
INDICE = "conhecimentos_gerais"


class ConhecimentoIn(BaseModel):
    """
    DTO de entrada para criar/atualizar um conhecimento (titulo + corpo).

    Equivalente Java: um POJO/DTO de request com Bean Validation. O sufixo "In"
    deixa claro que é o objeto de ENTRADA (o que o cliente envia), distinto do
    que devolvemos. Herdar de BaseModel dá validação e desserialização do JSON
    de graça — sem getters/setters nem construtor escritos à mão.
    """
    titulo: str  # título do conhecimento. ≈ campo String do DTO.
    corpo: str   # texto/conteúdo do conhecimento. ≈ campo String do DTO.


def _hit_para_dict(hit: dict) -> dict:
    """
    Converte um "hit" (resultado) do Elasticsearch para um dict simples.

    Por que existe: o ES devolve cada documento dentro de uma estrutura com
    metadados (_id, _source, _score...). Aqui "achatamos" para juntar o id com
    os campos do documento, no formato que o frontend espera.

    Equivalente Java: um método utilitário de mapeamento, como converter um
    ResultSet/row numa instância de DTO (rowMapper) — só que aqui o destino é
    um Map em vez de um objeto tipado.

    Args:
        hit (dict): um item da lista hits.hits do retorno do ES. `dict` é o
            mapa chave→valor do Python (≈ Map<String,Object>).

    Returns:
        dict: {"id": <_id>, <demais campos do _source>}.
    """
    # {"id": hit["_id"], **hit["_source"]}
    # O `**` aqui é o operador de "desempacotamento de dicionário": ele copia
    # todas as chaves/valores de hit["_source"] para dentro do novo dicionário.
    # Em Java seria: Map m = new HashMap<>(); m.put("id", id); m.putAll(source);
    return {"id": hit["_id"], **hit["_source"]}


@router.post("", status_code=201)
def criar(conhecimento: ConhecimentoIn):
    """
    Cria um documento de conhecimento no índice.

    Equivalente Java: método @POST que recebe um @RequestBody e devolve 201.
    `es.index(...)` é o análogo de um INSERT (persist) no DAO/Repository.

    Args:
        conhecimento (ConhecimentoIn): body JSON validado e injetado pelo FastAPI
            (≈ @RequestBody ConhecimentoIn).

    Returns:
        dict: o documento criado, incluindo o id gerado e o criado_em.
            Formato {"id": str, "titulo": str, "corpo": str, "criado_em": str}.

    Raises:
        Propaga erros do cliente ES como HTTP 500 (≈ exceção não tratada no
            Resource virando 500).
    """
    es = get_client()
    # monta o documento a gravar. dict literal ≈ Map<String,Object>.
    doc = {
        "titulo": conhecimento.titulo,  # acesso a atributo direto (≈ getTitulo()).
        "corpo": conhecimento.corpo,
        # datetime.now(timezone.utc) = "agora" em UTC; .isoformat() gera a string
        # ISO-8601 (ex.: 2026-06-07T12:00:00+00:00), formato que o ES entende como
        # date. ≈ OffsetDateTime.now(ZoneOffset.UTC).toString() no Java.
        "criado_em": datetime.now(timezone.utc).isoformat(),
    }
    # es.index grava o documento e gera um _id automaticamente.
    # refresh="wait_for": espera o documento ficar visível para buscas antes de
    # retornar (consistência imediata) — útil para o frontend ver o dado logo após
    # criar. Não tem equivalente direto no JDBC; lembra um flush/commit síncrono.
    res = es.index(index=INDICE, document=doc, refresh="wait_for")
    # devolve o doc com o id na frente. `**doc` espalha os campos do doc no dict.
    return {"id": res["_id"], **doc}


@router.get("")
def listar():
    """
    Lista todos os conhecimentos, mais recentes primeiro.

    Equivalente Java: método @GET que retorna uma coleção. A query match_all é
    o análogo de um `SELECT * FROM conhecimentos ORDER BY criado_em DESC`.

    Args:
        Nenhum.

    Returns:
        list[dict]: lista de documentos achatados (id + campos).
            ≈ List<Map<String,Object>> em JSON.
    """
    es = get_client()
    # es.search executa a busca. Parâmetros por nome (keyword arguments):
    #   query={"match_all": {}} → traz todos os documentos.
    #   size=1000 → limite de resultados (ES pagina; default é 10). ≈ LIMIT 1000.
    #   sort=... → ordena por criado_em desc. ≈ ORDER BY criado_em DESC.
    res = es.search(
        index=INDICE,
        query={"match_all": {}},
        size=1000,
        sort=[{"criado_em": {"order": "desc"}}],
    )
    # LIST COMPREHENSION: [transforma(x) for x in colecao].
    # Aqui: para cada hit em res["hits"]["hits"], aplica _hit_para_dict.
    # Em Java seria stream().map(this::hitParaDict).collect(toList()).
    return [_hit_para_dict(h) for h in res["hits"]["hits"]]


# IMPORTANTE: definir /busca antes de /{id} para não ser capturado pela rota dinâmica.
# (Em FastAPI as rotas são avaliadas na ordem de declaração; se /{id} viesse
#  antes, a URL /conhecimentos/busca casaria com {id}="busca". O mesmo cuidado
#  vale no JAX-RS quando há conflito entre /{id} e um caminho literal.)
@router.get("/busca")
def buscar(termo: str = Query(..., description="Termo de busca full-text")):
    """
    Busca full-text nos campos titulo e corpo.

    Equivalente Java: método @GET com @QueryParam("termo"). A consulta
    multi_match é a busca textual do ES (sem equivalente exato em SQL puro;
    lembra um LIKE/full-text search, porém com relevância/scoring).

    Args:
        termo (str): texto a procurar, vindo da query string (?termo=...).
            `Query(...)` configura esse parâmetro; o `...` (Ellipsis) marca o
            parâmetro como OBRIGATÓRIO — ≈ @QueryParam("termo") sem default,
            exigido. `description=` aparece na documentação Swagger.

    Returns:
        list[dict]: documentos que casaram com o termo (id + campos),
            ordenados por relevância pelo próprio ES.
    """
    es = get_client()
    res = es.search(
        index=INDICE,
        # multi_match procura "query" em vários "fields" ao mesmo tempo.
        query={"multi_match": {"query": termo, "fields": ["titulo", "corpo"]}},
        size=1000,
    )
    return [_hit_para_dict(h) for h in res["hits"]["hits"]]


@router.get("/{id}")
def obter(id: str):
    """
    Busca um conhecimento pelo seu ID.

    Equivalente Java: método @GET @Path("/{id}") com @PathParam("id"). É o
    análogo de um findById do DAO/Repository (SELECT ... WHERE _id = ?).

    Args:
        id (str): identificador do documento, vindo da URL (path variable).

    Returns:
        dict: o documento (id + campos).

    Raises:
        HTTPException(404): se não existir documento com esse id.
            ≈ throw new WebApplicationException(NOT_FOUND).
    """
    es = get_client()
    if not es.exists(index=INDICE, id=id):  # checa existência antes de buscar.
        raise HTTPException(status_code=404, detail="Conhecimento não encontrado.")
    res = es.get(index=INDICE, id=id)  # busca pontual por id (≈ findById).
    return {"id": res["_id"], **res["_source"]}


@router.put("/{id}")
def atualizar(id: str, conhecimento: ConhecimentoIn):
    """
    Atualiza titulo e corpo de um conhecimento existente.

    Equivalente Java: método @PUT @Path("/{id}") que combina @PathParam("id")
    com @RequestBody. É o análogo de um UPDATE (merge) no DAO/Repository.

    Args:
        id (str): id do documento a atualizar (path variable).
        conhecimento (ConhecimentoIn): novos valores, do body JSON.

    Returns:
        dict: o documento já atualizado (id + campos), relido do ES.

    Raises:
        HTTPException(404): se o documento não existir.
    """
    es = get_client()
    if not es.exists(index=INDICE, id=id):
        raise HTTPException(status_code=404, detail="Conhecimento não encontrado.")

    # es.update com `doc=` faz atualização PARCIAL: só os campos enviados mudam
    # (criado_em é preservado). ≈ um UPDATE setando apenas titulo e corpo.
    es.update(
        index=INDICE,
        id=id,
        doc={"titulo": conhecimento.titulo, "corpo": conhecimento.corpo},
        refresh="wait_for",  # garante visibilidade imediata pós-update.
    )
    res = es.get(index=INDICE, id=id)  # relê para devolver o estado final.
    return {"id": res["_id"], **res["_source"]}


@router.delete("/{id}")
def deletar(id: str):
    """
    Deleta um conhecimento pelo ID.

    Equivalente Java: método @DELETE @Path("/{id}") com @PathParam("id").
    É o análogo de um DELETE ... WHERE _id = ? do DAO/Repository.

    Args:
        id (str): id do documento a remover (path variable).

    Returns:
        dict: {"id": str, "deletado": True}.

    Raises:
        HTTPException(404): se o documento não existir.
    """
    es = get_client()
    if not es.exists(index=INDICE, id=id):
        raise HTTPException(status_code=404, detail="Conhecimento não encontrado.")

    es.delete(index=INDICE, id=id, refresh="wait_for")  # remove (≈ DELETE).
    return {"id": id, "deletado": True}
