"""
pages/1_conhecimentos_gerais.py — Tela de gestão de conhecimentos (Streamlit).

O que faz no projeto:
    Tela onde o usuário cria, busca (full-text), edita e exclui conhecimentos.
    Toda comunicação com o backend é feita via funções de api_client — esta
    página só cuida da interface e do fluxo de tela.

Equivalente Java:
    Uma página web (JSP/JSF/Servlet) da camada de apresentação que, para cada
    ação do usuário, chama um client de serviço e redesenha a tela. As funções
    `st.*` fazem o papel dos componentes de UI (como panels e inputs do JSF).

Por que o nome começa com "1_":
    No Streamlit, os arquivos dentro de `pages/` viram itens do menu lateral
    AUTOMATICAMENTE, e o prefixo numérico define a ORDEM (1_ aparece antes de 9_).
    É uma convenção de roteamento por nome de arquivo — não há um web.xml/rotas
    declaradas; a estrutura de pastas/arquivos é o roteamento.

Modelo de re-execução (relembrando):
    A cada clique/digitação, o Streamlit re-roda este script inteiro de cima a
    baixo. Por isso usamos `key=` nos widgets (para o framework distinguir cada
    um entre re-execuções) e `st.rerun()` para forçar um redesenho após uma ação.

Depende de:
    - streamlit
    - api_client (chamadas HTTP ao backend)
É usado por:
    - o Streamlit, que a carrega como uma página do menu lateral.
"""

import streamlit as st

import api_client  # nosso módulo cliente HTTP (≈ o stub do serviço remoto).

# configuração desta página (cada página pode ter a sua).
st.set_page_config(page_title="Conhecimentos Gerais", page_icon="📝", layout="wide")
st.title("📝 Conhecimentos Gerais")

# ------------------------------------------------------------------ Novo
# st.expander cria uma seção recolhível (sanfona/accordion). O `with ...:` é um
# CONTEXT MANAGER: tudo indentado dentro do bloco é renderizado DENTRO do
# expander. Equivalente Java: o try-with-resources (`with` ≈ try-with-resources),
# aqui usado para delimitar um container de layout (≈ abrir/fechar um panel JSF).
with st.expander("➕ Novo conhecimento", expanded=False):
    # st.form agrupa inputs cujo envio acontece de uma vez só (no submit), em vez
    # de re-rodar o script a cada tecla. clear_on_submit=True limpa os campos
    # após enviar. ≈ um <form> HTML com submit (em vez de auto-postback a cada
    # mudança de campo).
    with st.form("novo_conhecimento", clear_on_submit=True):
        # cada widget devolve o VALOR atual do campo. Aqui `titulo` recebe o texto
        # digitado (≈ request.getParameter("...") já tipado como String).
        titulo = st.text_input("Título")
        corpo = st.text_area("Corpo")  # text_area = caixa de texto multilinha.
        # botão de submit do form: devolve True na re-execução em que foi clicado.
        enviar = st.form_submit_button("Salvar")

    # após o form, tratamos o submit. `if enviar:` ≈ "if (clicouSubmit)".
    if enviar:
        # validação simples no cliente. str.strip() remove espaços das pontas
        # (≈ String.trim()); uma string vazia é "falsy" em Python, então
        # `not titulo.strip()` é True quando o título está em branco.
        if not titulo.strip():
            st.warning("O título é obrigatório.")  # caixa de aviso (amarela).
        else:
            # try/except = try/catch. Chamamos o backend e tratamos falhas de rede
            # ou status de erro (api_client faz raise_for_status()).
            try:
                api_client.criar_conhecimento(titulo, corpo)
                st.success("Conhecimento criado!")  # caixa de sucesso (verde).
                # st.rerun() reinicia o script do zero, atualizando a lista abaixo
                # com o novo item. ≈ um redirect/forward após o POST (padrão
                # Post/Redirect/Get) para a tela refletir o novo estado.
                st.rerun()
            except Exception as exc:  # noqa: BLE001
                # f-string interpola a exceção na mensagem (≈ String.format).
                st.error(f"Erro ao criar: {exc}")  # caixa de erro (vermelha).

# ------------------------------------------------------------------ Busca / lista
# campo de busca. placeholder é o texto-fantasma do input (≈ atributo placeholder
# do HTML). `termo` guarda o que foi digitado.
termo = st.text_input("🔎 Buscar", placeholder="Digite um termo para busca full-text...")

try:
    # se há termo digitado, busca; senão, lista tudo. Decisão feita a cada
    # re-execução do script.
    if termo.strip():
        itens = api_client.buscar_conhecimentos(termo.strip())
    else:
        itens = api_client.listar_conhecimentos()
except Exception as exc:  # noqa: BLE001
    st.error(f"Erro ao carregar conhecimentos: {exc}")
    itens = []  # lista vazia para o restante do código não quebrar.

# st.caption = texto pequeno/discreto. len(itens) = tamanho da lista (≈ size()).
st.caption(f"{len(itens)} resultado(s)")

# percorre os conhecimentos e desenha um "card" para cada um.
# `for item in itens:` é um for-each sobre a lista de dicts.
for item in itens:
    # st.container(border=True) desenha um quadro com borda (≈ um panel/card).
    with st.container(border=True):
        # item.get("titulo", padrao): acessa a chave com VALOR PADRÃO se ausente
        # (≈ map.getOrDefault("titulo", "(sem título)")), evitando KeyError.
        st.subheader(item.get("titulo", "(sem título)"))
        st.write(item.get("corpo", ""))  # st.write = saída genérica (texto/obj).
        # item["id"] (com colchetes) exige a chave existir; o id sempre vem do
        # backend. As crases viram fonte monoespaçada no Markdown da caption.
        st.caption(f"ID: `{item['id']}` · criado em {item.get('criado_em', '—')}")

        # st.columns(2) divide o espaço em 2 colunas lado a lado; retorna uma
        # tupla que desempacotamos em duas variáveis (≈ atribuição múltipla).
        # ≈ um layout de duas colunas (como um grid/flex de 2 células).
        col_editar, col_excluir = st.columns(2)

        # bloco da coluna "Editar".
        with col_editar:
            # st.popover abre um pequeno painel flutuante ao clicar (≈ um
            # modal/popover). Dentro dele, os campos de edição.
            with st.popover("✏️ Editar"):
                # value= preenche o input com o valor atual.
                # key= dá um ID ÚNICO ao widget; é OBRIGATÓRIO aqui porque o laço
                # cria vários inputs iguais e o Streamlit precisa diferenciá-los
                # entre re-execuções. f"titulo_{item['id']}" gera uma chave única
                # por item. (Sem analogia direta no JSF; lembra o id de componente.)
                novo_titulo = st.text_input(
                    "Título", value=item.get("titulo", ""), key=f"titulo_{item['id']}"
                )
                novo_corpo = st.text_area(
                    "Corpo", value=item.get("corpo", ""), key=f"corpo_{item['id']}"
                )
                # st.button devolve True na re-execução em que foi clicado.
                if st.button("Atualizar", key=f"atualizar_{item['id']}"):
                    try:
                        api_client.atualizar_conhecimento(item["id"], novo_titulo, novo_corpo)
                        st.success("Atualizado!")
                        st.rerun()  # redesenha a lista já atualizada.
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Erro ao atualizar: {exc}")

        # bloco da coluna "Excluir".
        with col_excluir:
            if st.button("🗑️ Excluir", key=f"excluir_{item['id']}"):
                try:
                    api_client.deletar_conhecimento(item["id"])
                    st.success("Excluído!")
                    st.rerun()  # redesenha sem o item removido.
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Erro ao excluir: {exc}")
