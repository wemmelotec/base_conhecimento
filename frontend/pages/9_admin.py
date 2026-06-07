"""
pages/9_admin.py — Tela de administração de índices do Elasticsearch (Streamlit).

O que faz no projeto:
    Tela administrativa para criar índices (informando nome e campos tipados),
    listar os índices existentes (com contagem de documentos e mappings) e
    deletá-los. Como toda página Streamlit, conversa com o backend só via
    api_client.

Equivalente Java:
    Uma página web da área administrativa (um "admin console") que monta um
    formulário dinâmico e chama o serviço remoto. As funções `st.*` são os
    componentes de UI; api_client é o stub do serviço.

Por que o nome começa com "9_":
    O prefixo numérico ordena as páginas no menu lateral do Streamlit. "9_" faz
    esta tela aparecer por último (depois da "1_"). Roteamento por nome de
    arquivo, sem configuração explícita de rotas.

Depende de:
    - streamlit
    - api_client (chamadas HTTP ao backend)
É usado por:
    - o Streamlit, que a carrega como página do menu lateral.
"""

import streamlit as st

import api_client

st.set_page_config(page_title="Admin", page_icon="⚙️", layout="wide")
st.title("⚙️ Administração de Índices")

# TIPOS_ES — opções de tipo de campo oferecidas ao montar um índice.
# É uma list de strings (≈ List<String> / um array fixo de opções).
# Constante em MAIÚSCULAS por convenção (≈ static final). Alimenta o selectbox.
TIPOS_ES = ["text", "keyword", "integer", "long", "float", "double", "boolean", "date"]

# ------------------------------------------------------------------ Criar índice
# seção recolhível com o formulário de criação (sem st.form aqui: queremos que
# a quantidade de campos reaja imediatamente ao number_input, re-rodando o
# script a cada mudança).
with st.expander("➕ Criar índice", expanded=False):
    # key= guarda o valor no st.session_state sob esse nome (estado que sobrevive
    # às re-execuções). st.session_state ≈ a HttpSession do Servlet: um espaço
    # chave→valor que persiste entre interações do mesmo usuário.
    nome = st.text_input("Nome do índice", key="novo_indice_nome")
    # st.number_input devolve um número; min/max/step limitam a faixa e o passo.
    # ≈ um input numérico com validação de intervalo.
    n_campos = st.number_input(
        "Quantidade de campos", min_value=1, max_value=20, value=1, step=1
    )

    campos = []  # acumula os campos válidos digitados (≈ new ArrayList<>()).
    # range(int(n_campos)): 0, 1, ..., n_campos-1. int(...) converte o número
    # (que pode vir como float) para inteiro, pois range exige int.
    # ≈ for (int i = 0; i < n; i++).
    for i in range(int(n_campos)):
        # duas colunas: nome do campo | tipo do campo.
        col_nome, col_tipo = st.columns(2)
        with col_nome:
            # key única por linha (i): o laço cria vários inputs; a chave evita
            # conflito entre eles nas re-execuções. f-string monta "campo_nome_0"...
            cnome = st.text_input(f"Campo {i + 1} — nome", key=f"campo_nome_{i}")
        with col_tipo:
            # st.selectbox = combo/dropdown; recebe a lista de opções e devolve a
            # escolhida. ≈ um <select> populado com TIPOS_ES.
            ctipo = st.selectbox(f"Campo {i + 1} — tipo", TIPOS_ES, key=f"campo_tipo_{i}")
        # só adiciona se o nome não estiver em branco (strip remove espaços).
        if cnome.strip():
            # dict literal por campo; list.append() ≈ List.add().
            campos.append({"nome": cnome.strip(), "tipo": ctipo})

    # botão de criar: True na re-execução do clique.
    if st.button("Criar índice"):
        # validações encadeadas com if/elif/else (elif = "else if" do Java).
        if not nome.strip():
            st.warning("Informe o nome do índice.")
        elif not campos:  # lista vazia é "falsy": `not campos` True se vazia.
            st.warning("Informe ao menos um campo válido.")
        else:
            try:
                api_client.criar_indice(nome.strip(), campos)
                st.success(f"Índice '{nome}' criado!")
                st.rerun()  # redesenha para a lista abaixo mostrar o novo índice.
            except Exception as exc:  # noqa: BLE001
                st.error(f"Erro ao criar índice: {exc}")

# st.divider desenha uma linha horizontal separadora (≈ <hr>).
st.divider()
st.subheader("Índices existentes")

try:
    indices = api_client.listar_indices()
except Exception as exc:  # noqa: BLE001
    st.error(f"Erro ao listar índices: {exc}")
    indices = []

# `if not indices:` é True quando a lista está vazia (idioma Python para
# "if (lista.isEmpty())").
if not indices:
    st.caption("Nenhum índice encontrado.")

# desenha um card por índice.
for idx in indices:
    with st.container(border=True):
        # idx["nome"] exige a chave; idx.get("docs", 0) usa 0 se ausente.
        st.markdown(f"**{idx['nome']}** — {idx.get('docs', 0)} documento(s)")
        # expander aninhado para mostrar o mapping (schema) só quando o usuário quiser.
        with st.expander("Ver mappings"):
            # st.json renderiza um dict/objeto como JSON formatado e navegável.
            # ≈ exibir um objeto serializado de forma legível na tela.
            st.json(idx.get("mappings", {}))
        # botão de deletar, com key única por índice (usa o nome do índice).
        if st.button("🗑️ Deletar índice", key=f"deletar_{idx['nome']}"):
            try:
                api_client.deletar_indice(idx["nome"])
                st.success(f"Índice '{idx['nome']}' deletado!")
                st.rerun()  # redesenha a lista sem o índice removido.
            except Exception as exc:  # noqa: BLE001
                st.error(f"Erro ao deletar índice: {exc}")
