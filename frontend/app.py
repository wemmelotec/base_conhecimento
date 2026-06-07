"""
app.py — Página inicial (home) do frontend Streamlit.

O que faz no projeto:
    É a tela de entrada da aplicação Streamlit: define a configuração da página e
    mostra um texto de boas-vindas com a navegação. As demais telas ficam na
    pasta `pages/` e o Streamlit monta o menu lateral automaticamente a partir
    delas.

Equivalente Java:
    Pense numa JSP/Servlet da página inicial (a "index") de uma app web — só que
    aqui a "renderização" é feita por chamadas de função (st.title, st.markdown)
    em vez de tags HTML. Não há um controller separado: no Streamlit, o próprio
    SCRIPT é executado de cima a baixo a cada interação para redesenhar a tela.

Modelo de execução do Streamlit (importante para quem vem do Java):
    Não existe um loop de eventos com callbacks como em JSF. A cada interação do
    usuário, o Streamlit RE-EXECUTA o script inteiro, de cima para baixo, e
    redesenha a UI. É um modelo "script roda tudo de novo" — diferente do ciclo
    request→servlet→resposta tradicional, embora o efeito (redesenhar a página)
    seja parecido.

Como é executado:
    Pelo comando `streamlit run app.py` (vide Dockerfile). Não há `main()`; o
    arquivo em si é o programa. ≈ o container que carrega e serve a página.

Depende de:
    - biblioteca streamlit
É usado por:
    - é o entrypoint do serviço frontend (Dockerfile / docker-compose).
"""

# `import streamlit as st` importa a lib e a apelida de `st` (alias).
# O alias é só um nome mais curto p/ usar no código (≈ um import estático
# conveniente). `st` é a convenção universal da comunidade Streamlit.
import streamlit as st

# st.set_page_config configura a aba/página (título, ícone, layout). Deve ser a
# PRIMEIRA chamada Streamlit do script. ≈ definir <title> e metadados da página.
# layout="wide" usa a largura total da tela.
st.set_page_config(page_title="Base de Conhecimento", page_icon="📚", layout="wide")

# st.title renderiza um título grande (≈ <h1>). No Streamlit, "escrever na tela"
# é chamar funções como esta, não retornar HTML.
st.title("📚 Base de Conhecimento")

# st.markdown renderiza texto em Markdown (negrito com **, listas com -, etc.).
# A string entre triplas aspas é uma string multilinha (≈ text block do Java 15+,
# os """ ... """). ≈ escrever um bloco de conteúdo formatado na página.
st.markdown(
    """
    Bem-vindo à **Base de Conhecimento**.

    Use o menu lateral para navegar:

    - **📝 Conhecimentos Gerais** — criar, buscar, editar e remover conhecimentos.
    - **⚙️ Admin** — gerenciar os índices do Elasticsearch.
    """
)

# st.info exibe uma caixa de destaque informativa (azul). ≈ um "alert"/banner
# informativo na página. As crases em `API_URL` são Markdown para fonte de código.
st.info("Backend FastAPI + Elasticsearch 8.x. Configure a API via variável `API_URL`.")
