"""
routes/__init__.py — Marca a pasta `routes` como um "pacote" Python.

O que faz no projeto:
    A simples presença deste arquivo transforma a pasta `routes/` em um pacote
    importável. É o que permite escrever `from routes import indices,
    conhecimentos` lá no main.py. O arquivo pode ficar vazio (só esta docstring).

Equivalente Java:
    É o análogo da declaração `package routes;` no topo das classes Java — ou,
    de forma mais visual, o equivalente a ter uma pasta de pacote reconhecida
    pelo classpath. Em Java a pasta já é o pacote; em Python, historicamente,
    era o arquivo __init__.py que "promovia" a pasta a pacote.

Sobre o nome "dunder":
    __init__ usa "dunder" (double underscore, _ _ antes e depois). É uma
    convenção do Python para nomes especiais reconhecidos pela própria
    linguagem. Aqui o __init__.py também roda automaticamente quando o pacote
    é importado — funcionaria como um bloco de inicialização estático do pacote,
    parecido com um `static { ... }` de classe Java, caso quiséssemos colocar
    código de setup. Neste projeto não precisamos, então deixamos só a doc.

Depende de: nada.
É usado por: main.py (ao importar os módulos de rotas deste pacote).
"""
