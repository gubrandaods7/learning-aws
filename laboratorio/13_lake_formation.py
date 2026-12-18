"""Tema 13. Etiquetas: o que cada papel enxerga, e o que muda quando nasce uma tabela nova."""
#@ regras
catalogo = {                                            # etiquetas em tabela; a coluna pode trocar a herdada
    "pedidos":  {"dominio": "vendas", "sensivel": "nao",
                 "colunas": {"id": {}, "valor": {}, "uf": {}}},
    "clientes": {"dominio": "vendas", "sensivel": "nao",
                 "colunas": {"id": {}, "nome": {}, "cpf": {"sensivel": "sim"}}},
    "folha":    {"dominio": "rh", "sensivel": "sim",
                 "colunas": {"id": {}, "salario": {}}}}
concessoes = {                                          # papel: precisa casar com TODAS as etiquetas
    "analista_vendas": {"dominio": {"vendas"}, "sensivel": {"nao"}},
    "antifraude":      {"dominio": {"vendas"}, "sensivel": {"nao", "sim"}},
    "rh":              {"dominio": {"rh"},     "sensivel": {"nao", "sim"}}}
def enxerga(papel):
    g, v = concessoes[papel], {}
    for t, d in catalogo.items():
        tab = {k: d[k] for k in ("dominio", "sensivel")}
        cols = [c for c, e in d["colunas"].items() if all({**tab, **e}[k] in ok for k, ok in g.items())]
        if cols: v[t] = cols
    return v
#@
def mostra():
    for p in concessoes: print(f"{p:16}", "; ".join(f"{t}({', '.join(c)})" for t, c in enxerga(p).items()))
print("@@ antes"); mostra()
#@ nova
catalogo["devolucoes"] = {"dominio": "vendas", "sensivel": "nao", "colunas": {"id": {}, "motivo": {}}}
#@
print("@@ depois"); mostra()
