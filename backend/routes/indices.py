"""
routes/indices.py — Endpoints REST de administração de índices do Elasticsearch.

O que faz no projeto:
    Expõe a API HTTP para listar, criar e deletar índices do ES. Um "índice" no
    Elasticsearch é o análogo de uma TABELA no banco relacional, e o "mapping"
    é o análogo do schema/DDL dessa tabela (os tipos das colunas).

Equivalente Java:
    Este módulo inteiro equivale a um JAX-RS Resource anotado com
    @Path("/indices") (ou a um Servlet mapeado nessa URL). Cada função abaixo
    com @router.get/post/delete corresponde a um método @GET/@POST/@DELETE.

    O `router` é o agrupador desses endpoints — pense nele como a própria classe
    do Resource, que depois é "registrada" na aplicação (em main.py via
    include_router, equivalente a registrar o Resource na Application JAX-RS).

Depende de:
    - es_client.get_client() para falar com o Elasticsearch
    - FastAPI (APIRouter, HTTPException) e Pydantic (BaseModel)
É usado por:
    - main.py, que inclui este router na aplicação
    - indiretamente pelo frontend (frontend/api_client.py chama estas rotas)
"""

# List[X] é a dica de tipo para "lista de X" (≈ List<X> do Java). Vem do módulo
# typing porque, na versão alvo, a forma `list[X]` minúscula nem sempre é usada
# em anotações de atributos de classe sem import.
from typing import List

# APIRouter: agrupa rotas (≈ a classe do JAX-RS Resource).
# HTTPException: exceção que o FastAPI converte em resposta HTTP de erro
#                (≈ throw new WebApplicationException(status) do JAX-RS).
from fastapi import APIRouter, HTTPException
# BaseModel: classe-base do Pydantic para criar objetos validados a partir do
# JSON da requisição (≈ um POJO/DTO com Bean Validation embutido).
from pydantic import BaseModel

# importa a função que devolve o cliente ES singleton (camada de "conexão").
from es_client import get_client

# router — agrupador dos endpoints deste arquivo.
# prefix="/indices": toda rota daqui começa com /indices (≈ @Path("/indices")).
# tags=["indices"]: rótulo usado para agrupar os endpoints na doc Swagger.
# Equivalente Java: a anotação @Path na classe + agrupamento no OpenAPI.
router = APIRouter(prefix="/indices", tags=["indices"])


class Campo(BaseModel):
    """
    DTO de um campo de índice (nome + tipo), recebido dentro do JSON.

    Equivalente Java: um POJO/DTO simples, porém com validação automática —
    como um Bean anotado com @NotNull. Ao herdar de BaseModel (Pydantic), o
    objeto valida e converte os tipos sozinho a partir do JSON da requisição.

    Tipagem e construtor em Python x Java:
        - Em Java você declararia `private String nome;` + getters/setters +
          construtor. Aqui basta declarar `nome: str` no corpo da classe.
        - O `: str` é uma anotação de tipo (≈ o tipo do atributo). O Pydantic a
          usa para validar e converter; o Python puro não obriga o tipo, mas o
          Pydantic passa a obrigar.
        - O construtor (__init__) é gerado automaticamente pelo Pydantic, então
          não precisamos escrevê-lo (diferente do Java, onde você o codifica).
    """
    nome: str  # nome do campo (ex.: "titulo"). ≈ atributo String do POJO.
    tipo: str  # tipo ES do campo (ex.: "text", "keyword"). ≈ atributo String.


class NovoIndice(BaseModel):
    """
    DTO do corpo (body) para criar um índice: nome + lista de campos.

    Equivalente Java: um POJO/DTO de request, contendo uma List<Campo>.
    O FastAPI desserializa o JSON do body diretamente neste objeto, validando-o
    — exatamente o papel de um @RequestBody + Bean Validation no mundo Java.

    Composição de DTOs:
        `campos: List[Campo]` significa "uma lista de objetos Campo"
        (≈ List<Campo>). O Pydantic valida recursivamente cada item da lista.
    """
    nome: str          # nome do índice a criar (≈ nome da tabela).
    campos: List[Campo]  # colunas/campos do índice. ≈ List<Campo> do Java.


@router.get("")
def listar_indices():
    """
    Lista todos os índices do ES (ignora os de sistema, iniciados com ".").

    Equivalente Java: um método @GET de um JAX-RS Resource que devolve uma
    coleção serializada em JSON. A consulta ao ES faz o papel do acesso ao banco
    (SELECT) — só que via a API do Elasticsearch em vez de SQL/JDBC.

    Args:
        Nenhum — é um GET sem parâmetros.

    Returns:
        list[dict]: lista de dicionários, um por índice, no formato
            {"nome": str, "docs": int, "mappings": dict}. Em Java seria um
            List<Map<String, Object>> serializado em JSON pelo framework.

    Raises:
        Propaga erros do cliente ES (ex.: indisponibilidade) — o FastAPI os
            converte em resposta HTTP 500, como uma exceção não tratada num
            Resource viraria um 500 no JAX-RS.
    """
    es = get_client()  # pega a conexão (≈ EntityManager/Connection).
    resultado = []     # lista vazia que vamos preenchendo (≈ new ArrayList<>()).

    # es.indices.get(index="*") devolve TODOS os índices ("*" = curinga).
    # Iterar sobre o retorno percorre os NOMES dos índices (as chaves).
    nomes = es.indices.get(index="*")
    for nome in nomes:
        # Índices internos do ES começam com ".": pulamos com `continue`.
        # `str.startswith(...)` ≈ String.startsWith(...) do Java.
        if nome.startswith("."):
            continue  # `continue` funciona igual ao do Java: vai p/ a próxima volta.

        # estatísticas do índice — daqui tiramos a contagem de documentos.
        stats = es.indices.stats(index=nome)
        # acesso encadeado por chaves no dicionário (≈ map.get("a").get("b")...).
        # Em Python, dict["chave"] busca pela chave; "primaries" são os shards
        # primários, e docs.count é o total de documentos do índice.
        n_docs = stats["indices"][nome]["primaries"]["docs"]["count"]
        # mapping (schema) do índice: tipos de cada campo. ≈ metadados da tabela.
        mappings = es.indices.get_mapping(index=nome)[nome]["mappings"]

        # monta um dicionário e adiciona à lista. dict literal {chave: valor}
        # equivale a um Map<String,Object>. list.append() ≈ List.add().
        resultado.append({"nome": nome, "docs": n_docs, "mappings": mappings})

    # ordena por nome antes de devolver.
    # sorted(iteravel, key=...) devolve uma NOVA lista ordenada.
    # `key=lambda i: i["nome"]` é uma função anônima (≈ Comparator via lambda
    # `Comparator.comparing(i -> i.get("nome"))`). lambda param: expressao.
    return sorted(resultado, key=lambda i: i["nome"])


@router.post("", status_code=201)
def criar_indice(indice: NovoIndice):
    """
    Cria um índice novo com os campos informados.

    Equivalente Java: um método @POST de um JAX-RS Resource que recebe um
    @RequestBody (aqui o objeto `indice`) e devolve 201 Created. Criar o índice
    com seu mapping é o análogo de executar um CREATE TABLE com colunas tipadas.

    Args:
        indice (NovoIndice): corpo da requisição já validado pelo Pydantic.
            FastAPI injeta este parâmetro a partir do JSON do body — exatamente
            como o @RequestBody NovoIndice numa assinatura JAX-RS/Spring.

    Returns:
        dict: {"nome": str, "criado": True}. ≈ Map<String,Object> serializado.
            O status HTTP 201 vem de `status_code=201` no decorator (≈ devolver
            Response.status(CREATED) no JAX-RS).

    Raises:
        HTTPException(409): se já existir um índice com esse nome (conflito).
            ≈ throw new WebApplicationException(Response.Status.CONFLICT).
    """
    es = get_client()

    # checagem de existência antes de criar (≈ verificar se a tabela já existe).
    if es.indices.exists(index=indice.nome):
        # HTTPException é o jeito do FastAPI de devolver um erro HTTP específico.
        # ≈ throw new WebApplicationException(409). status_code = código HTTP;
        # detail = mensagem que vai no corpo da resposta de erro.
        raise HTTPException(status_code=409, detail=f"Índice '{indice.nome}' já existe.")

    # DICT COMPREHENSION: constrói um dict a partir de uma iteração, em uma linha.
    # {campo.nome: {"type": campo.tipo} for campo in indice.campos}
    # lê-se: "para cada campo na lista, crie a entrada nome -> {type: tipo}".
    # Em Java seria um for percorrendo a List e dando put() num HashMap.
    # `indice.campos` acessa o atributo do objeto (≈ indice.getCampos()); note
    # que em Python o acesso a atributo é direto, sem getter.
    properties = {campo.nome: {"type": campo.tipo} for campo in indice.campos}

    # cria o índice de fato. Os argumentos são "keyword arguments" (nome=valor),
    # uma forma de passar parâmetros por nome — torna a chamada autoexplicativa.
    # Java não tem isso nativamente (você passaria posicionalmente ou via builder).
    es.indices.create(
        index=indice.nome,
        mappings={"properties": properties},
        settings={"number_of_shards": 1, "number_of_replicas": 0},
    )

    return {"nome": indice.nome, "criado": True}


@router.delete("/{nome}")
def deletar_indice(nome: str):
    """
    Deleta um índice pelo nome.

    Equivalente Java: um método @DELETE de um JAX-RS Resource com um path param,
    como `@DELETE @Path("/{nome}")`. Apagar o índice é o análogo de um DROP TABLE.

    Args:
        nome (str): nome do índice, vindo da URL. O `{nome}` no decorator é uma
            variável de caminho (path variable) que o FastAPI casa com o
            parâmetro de mesmo nome — exatamente o papel do @PathParam("nome")
            do JAX-RS (ou @PathVariable do Spring).

    Returns:
        dict: {"nome": str, "deletado": True}. ≈ Map<String,Object> em JSON.

    Raises:
        HTTPException(404): se o índice não existir.
            ≈ throw new WebApplicationException(Response.Status.NOT_FOUND).
    """
    es = get_client()

    # `not` é o operador lógico de negação (≈ `!` do Java).
    if not es.indices.exists(index=nome):
        raise HTTPException(status_code=404, detail=f"Índice '{nome}' não encontrado.")

    es.indices.delete(index=nome)  # remove o índice (≈ DROP TABLE).
    return {"nome": nome, "deletado": True}
