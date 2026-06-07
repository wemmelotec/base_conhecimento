"""
es_client.py — Conexão com o Elasticsearch (camada de acesso ao "banco").

O que faz no projeto:
    Centraliza a criação e o reaproveitamento da conexão (cliente) com o
    Elasticsearch. Toda parte do backend que precisa falar com o ES pede a
    conexão aqui, em vez de criar a sua própria.

Equivalente Java:
    Semelhante a uma classe de ConnectionFactory / DataSource no Java EE —
    o ponto único que sabe como abrir e fornecer a conexão com o banco.
    No Java você normalmente injetaria um DataSource via @Resource e o
    pool de conexões cuidaria do resto; aqui nós mesmos guardamos uma
    instância única (singleton) e a reaproveitamos via get_client().

    O objeto Elasticsearch faz o papel da Connection/EntityManager do JDBC/JPA:
    é por ele que você executa as operações (index, search, get, delete...).

Conceito de "módulo" em Python:
    Em Java, um arquivo .java normalmente contém uma classe. Em Python, um
    arquivo .py é um "módulo": um agrupador de funções, variáveis e classes
    que pode ser importado por outros módulos com `import es_client` ou
    `from es_client import get_client`. Pense no módulo como uma classe
    utilitária com membros estáticos — você não precisa instanciar nada
    para usar `es_client.get_client()`.

Depende de:
    - variável de ambiente ES_HOST (endereço do Elasticsearch)
    - biblioteca `elasticsearch` (cliente oficial)
É usado por:
    - main.py (no startup, para criar o índice padrão)
    - routes/indices.py e routes/conhecimentos.py (em cada requisição)
"""

# imports da biblioteca padrão do Python (vêm "de fábrica", sem instalar nada).
# Equivalente Java: pacotes do JDK como java.util.logging, java.lang.System.
import logging  # logging: equivalente ao java.util.logging / SLF4J / Log4j.
import os       # os: acesso ao sistema operacional (variáveis de ambiente etc.).
import time     # time: utilitários de tempo; usamos time.sleep() (≈ Thread.sleep()).
from typing import Optional  # Optional[X]: dica de tipo p/ "pode ser X ou None".

# import de biblioteca de terceiros (declarada no requirements.txt).
# Equivalente Java: uma dependência do pom.xml importada com `import com....`.
from elasticsearch import Elasticsearch  # a classe-cliente do ES (≈ Connection JDBC).

# logger do módulo. __name__ é uma variável mágica do Python que contém o nome
# do módulo atual (ex.: "es_client"); assim os logs saem identificados pela origem.
# Equivalente Java: Logger logger = Logger.getLogger(EsClient.class.getName());
logger = logging.getLogger(__name__)

# ES_HOST — endereço do Elasticsearch, lido da variável de ambiente.
# os.getenv(chave, padrao) retorna o valor da env var ou o 2º argumento se ela
# não existir (fallback). Aqui o padrão "http://localhost:9200" serve para rodar
# fora do Docker. Dentro do compose, ES_HOST é injetado como http://elastic:9200.
# Equivalente Java: System.getenv("ES_HOST") com valor padrão tratado à mão;
# no Java EE seria uma entrada de configuração (persistence.xml / @Resource).
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")

# _client — guarda a instância única do cliente ES (padrão Singleton).
# Convenção Python: o prefixo "_" sinaliza "privado ao módulo" — não é para ser
# usado de fora. Python não tem o modificador `private` do Java; a privacidade
# é por convenção, não imposta pelo compilador.
# O tipo é Optional[Elasticsearch] porque começa como None (≈ null) e só recebe
# o cliente de verdade após a primeira conexão (inicialização preguiçosa / lazy).
_client: Optional[Elasticsearch] = None


def _connect(max_retries: int = 30, base_delay: float = 1.0) -> Elasticsearch:
    """
    Tenta conectar ao Elasticsearch com retry e backoff exponencial.

    Por que existe: dentro do Docker, o backend pode subir antes de o ES estar
    pronto para aceitar conexões. Em vez de falhar de imediato, tentamos várias
    vezes, esperando cada vez um pouco mais (backoff), até o ES responder.

    Equivalente Java: um laço de retry em volta de DriverManager.getConnection(),
    como os que se faz no boot de uma app que depende do banco — ou o
    "retry interceptor" de frameworks. O `time.sleep()` equivale a Thread.sleep().

    Args:
        max_retries (int): número máximo de tentativas. O sufixo `= 30` é um
            valor padrão do parâmetro (default argument). Em Java você obteria o
            mesmo efeito com sobrecarga de métodos (method overloading); Python
            não tem overloading, usa parâmetros com valor padrão.
        base_delay (float): espera inicial em segundos entre tentativas; dobra a
            cada falha. `float` ≈ double do Java.

    Returns:
        Elasticsearch: o cliente já conectado e validado via ping().
            Equivalente a retornar uma Connection já aberta e testada.

    Raises:
        RuntimeError: se esgotar todas as tentativas sem conseguir conectar.
            `raise` é o `throw` do Java; RuntimeError ≈ uma RuntimeException
            (não checada). No Java EE poderia ser uma EJBException/SQLException.
    """
    # variáveis locais. Note que em Python não se declara o tipo antes do nome
    # (não existe `int delay`); a variável nasce quando recebe um valor.
    delay = base_delay
    last_error: Optional[Exception] = None  # guarda o último erro p/ a mensagem final.

    # range(1, max_retries + 1) gera os números 1, 2, ..., max_retries.
    # Equivalente Java: for (int attempt = 1; attempt <= max_retries; attempt++).
    # O `for ... in` do Python é sempre um "for-each" sobre uma sequência.
    for attempt in range(1, max_retries + 1):
        # try/except é o try/catch do Java.
        try:
            client = Elasticsearch(ES_HOST, request_timeout=10)  # abre a conexão.
            if client.ping():  # ping() checa se o ES respondeu (≈ SELECT 1 / isValid()).
                logger.info("Conectado ao Elasticsearch em %s", ES_HOST)
                return client  # sucesso: devolve o cliente e encerra a função.
            logger.warning("ES em %s ainda não respondeu ao ping (tentativa %d/%d)",
                           ES_HOST, attempt, max_retries)
        # `except Exception as exc` captura qualquer erro e o liga ao nome `exc`.
        # Equivalente Java: catch (Exception exc). O `# noqa` desliga um aviso do
        # linter sobre capturar exceção genérica — aqui é intencional.
        except Exception as exc:  # noqa: BLE001 - queremos capturar qualquer falha de conexão
            last_error = exc
            logger.warning("Tentativa %d/%d de conectar ao ES falhou: %s",
                           attempt, max_retries, exc)

        # espera antes da próxima tentativa. time.sleep recebe segundos.
        time.sleep(delay)
        # backoff exponencial: dobra a espera, mas nunca passa de 15s (teto).
        # min(a, b) devolve o menor dos dois (≈ Math.min do Java).
        delay = min(delay * 2, 15)  # backoff exponencial com teto de 15s

    # Se o laço terminou sem `return`, todas as tentativas falharam: lançamos erro.
    # f"...{var}..." é uma f-string: interpolação de variáveis dentro do texto,
    # equivalente a String.format("...%s...", var) ou concatenação com +.
    raise RuntimeError(
        f"Não foi possível conectar ao Elasticsearch em {ES_HOST}. Último erro: {last_error}"
    )


def get_client() -> Elasticsearch:
    """
    Retorna o cliente conectado ao Elasticsearch (Singleton preguiçoso).

    Equivalente Java: um método getConnection() de um ConnectionPool — você não
    cria uma nova conexão a cada chamada; reutiliza a instância já existente.
    O padrão "criar só na primeira chamada" é o lazy initialization clássico.

    Args:
        Nenhum — a conexão é criada na primeira chamada e reusada nas seguintes.

    Returns:
        Elasticsearch: o cliente pronto para executar operações.
            No Java seria equivalente a uma Connection ou um EntityManager.

    Raises:
        RuntimeError: propagado de _connect() caso o ES não fique disponível
            após todas as tentativas de retry.
    """
    # `global _client` avisa ao Python que vamos REatribuir a variável de módulo
    # _client (e não criar uma nova variável local com esse nome). Sem isso, a
    # linha `_client = ...` criaria uma local e a de fora continuaria None.
    # Em Java esse cuidado não existe: você simplesmente atribui o campo da classe.
    global _client
    if _client is None:  # `is None` é a forma idiomática de checar null em Python.
        _client = _connect()  # primeira chamada: conecta de fato.
    return _client
