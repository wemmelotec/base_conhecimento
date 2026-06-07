"""
main.py — Ponto de entrada e composição da aplicação FastAPI.

O que faz no projeto:
    Cria a aplicação web (FastAPI), registra os routers (grupos de endpoints) e,
    no startup, garante que o índice padrão "conhecimentos_gerais" exista no
    Elasticsearch. É o arquivo que o uvicorn carrega para servir a API.

Equivalente Java:
    Faz o papel da classe Application do JAX-RS (onde você registra os Resources)
    combinada com um listener de inicialização do container — algo como um
    @ApplicationScoped @Startup bean, ou um ServletContextListener
    (contextInitialized) que prepara recursos quando a aplicação sobe.

    O objeto `app` é a própria aplicação web (≈ a instância da Application JAX-RS
    / o contexto do servlet container). `include_router(...)` equivale a
    registrar cada Resource na Application.

Como é executado:
    Não há um `main()` aqui. O servidor uvicorn importa este módulo e usa o
    objeto `app` (vide Dockerfile: `uvicorn main:app`). Em Java, o "main" fica
    no container de aplicação (Tomcat/WildFly), que carrega a app — mesma ideia:
    quem dá o boot é o servidor, não uma `public static void main`.

Depende de:
    - es_client.get_client() (conexão ES)
    - routes.indices e routes.conhecimentos (os endpoints)
    - FastAPI
É usado por:
    - uvicorn (servidor ASGI), que serve o objeto `app`.
"""

import logging
# asynccontextmanager: transforma uma função em um "gerenciador de contexto"
# assíncrono, com fase de setup (antes do yield) e teardown (depois do yield).
# Equivalente Java: a ideia do try-with-resources (recurso aberto/fechado em
# blocos bem definidos) aplicada ao ciclo de vida da aplicação (startup/shutdown).
from contextlib import asynccontextmanager

from fastapi import FastAPI

from es_client import get_client
# importa os MÓDULOS de rota inteiros (não funções individuais), para depois
# acessar `indices.router` e `conhecimentos.router`. ≈ importar duas classes
# Resource para registrá-las na Application.
from routes import conhecimentos, indices

# configuração global de logging (nível INFO). ≈ configurar o Logger root/Log4j.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# INDICE_PADRAO — índice (≈ tabela) criado automaticamente no startup.
INDICE_PADRAO = "conhecimentos_gerais"

# MAPPINGS_PADRAO — o "schema" do índice: tipos de cada campo.
# É um dict (≈ Map<String,Object>) que descreve as colunas. "text" é campo
# textual analisado (full-text); "date" é data/hora. ≈ o DDL/CREATE TABLE.
MAPPINGS_PADRAO = {
    "properties": {
        "titulo": {"type": "text"},
        "corpo": {"type": "text"},
        "criado_em": {"type": "date"},
    }
}

# SETTINGS_PADRAO — configurações físicas do índice (shards/réplicas).
# 1 shard e 0 réplicas: suficiente para ambiente local de nó único.
# ≈ parâmetros de armazenamento/particionamento da tabela.
SETTINGS_PADRAO = {
    "number_of_shards": 1,
    "number_of_replicas": 0,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gerencia o ciclo de vida da aplicação: roda o setup no startup.

    Aqui, no boot, garantimos que o índice padrão exista (criando-o se faltar).
    Tudo ANTES do `yield` roda na subida; o que viesse DEPOIS do `yield` rodaria
    no shutdown (aqui não precisamos de teardown).

    Equivalente Java: o método contextInitialized() de um ServletContextListener,
    ou um @PostConstruct de um bean @Startup — código que prepara recursos quando
    a aplicação sobe. O par antes/depois do yield espelha o
    contextInitialized()/contextDestroyed() (ou @PostConstruct/@PreDestroy).

    Sobre `async def`:
        Define uma função assíncrona (corrotina). É o modelo de concorrência do
        Python para I/O não bloqueante. Equivalente conceitual: um método que
        retorna CompletableFuture / programação reativa. O FastAPI sabe executá-la
        no seu event loop.

    Args:
        app (FastAPI): a instância da aplicação, fornecida pelo próprio FastAPI
            ao iniciar (injeção pelo framework, ≈ recebê-la do container).

    Returns:
        Não retorna valor; usa `yield` para marcar o ponto entre
        startup (antes) e shutdown (depois). É o que o decorator
        @asynccontextmanager espera.
    """
    es = get_client()  # obtém a conexão (e, na 1ª vez, faz o retry/backoff).
    # cria o índice apenas se ele ainda não existir (idempotente no boot).
    if not es.indices.exists(index=INDICE_PADRAO):
        es.indices.create(
            index=INDICE_PADRAO,
            mappings=MAPPINGS_PADRAO,
            settings=SETTINGS_PADRAO,
        )
        # logging com %s e args: o logger só formata se o nível estiver ativo
        # (lazy). ≈ logger.info("Índice {} criado", INDICE_PADRAO) do SLF4J.
        logger.info("Índice '%s' criado.", INDICE_PADRAO)
    else:
        logger.info("Índice '%s' já existe.", INDICE_PADRAO)
    # `yield` entrega o controle ao FastAPI: a aplicação fica no ar a partir
    # daqui. Quando ela for desligada, a execução retomaria após o yield.
    yield


# app — a aplicação web. title aparece na doc Swagger; lifespan registra o
# gerenciador de ciclo de vida acima. ≈ instanciar/registrar a Application JAX-RS.
app = FastAPI(title="Base de Conhecimento API", lifespan=lifespan)

# registra os grupos de endpoints na aplicação.
# ≈ registrar cada Resource (@Path) na Application do JAX-RS.
app.include_router(indices.router)
app.include_router(conhecimentos.router)


@app.get("/", tags=["health"])
def health():
    """
    Endpoint de verificação de saúde (health check) na raiz "/".

    Equivalente Java: um método @GET simples para liveness/readiness, como o que
    um balanceador de carga ou o Kubernetes consultam. ≈ um /health do JAX-RS.

    Args:
        Nenhum.

    Returns:
        dict: {"status": "ok", "service": "Base de Conhecimento API"}.
            ≈ Map<String,Object> serializado em JSON.
    """
    return {"status": "ok", "service": "Base de Conhecimento API"}
