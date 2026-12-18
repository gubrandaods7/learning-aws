"""Tema 22. Contrato de dados e impacto: o que quebra se eu mudar uma coluna?"""
#@ contrato
contrato = {                                              # coluna: (tipo, obrigatória)
    "pedido_id":  ("bigint", True),
    "cliente_id": ("bigint", True),
    "valor":      ("decimal(12,2)", True),
    "cupom":      ("string", False)}
def quebra(novo):
    r = []
    for c, (tipo, obrig) in contrato.items():
        if c not in novo: r.append(f"QUEBRA  {c}: sumiu")
        elif novo[c][0] != tipo: r.append(f"QUEBRA  {c}: era {tipo}, virou {novo[c][0]}")
        elif obrig and not novo[c][1]: r.append(f"QUEBRA  {c}: agora pode vir vazio")
    return r + [f"ok      {c}: coluna nova, não quebra" for c in novo if c not in contrato]
#@
novo = {"pedido_id": ("bigint", True), "cliente_id": ("string", True), "total": ("decimal(12,2)", True), "cupom": ("string", False), "canal": ("string", False)}
print("@@ contrato"); print(*quebra(novo), sep="\n")
#@ impacto
linhagem = {                                              # coluna: de onde ela vem
    "prata.pedidos.valor":      ["bronze.pedidos.vl_total"],
    "ouro.receita.total_dia":   ["prata.pedidos.valor"],
    "ouro.ticket.medio":        ["prata.pedidos.valor", "prata.pedidos.cliente_id"],
    "painel.diretoria.receita": ["ouro.receita.total_dia"]}
def depende_de(coluna, nivel=1):
    for alvo, origens in linhagem.items():
        if coluna in origens:
            yield nivel, alvo
            yield from depende_de(alvo, nivel + 1)
#@
print("@@ impacto"); print("bronze.pedidos.vl_total"); [print("  " * n + "└ " + a) for n, a in depende_de("bronze.pedidos.vl_total")]
