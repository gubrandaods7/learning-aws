"""Cria dados de uma loja inventada: dados/vendas/*.csv, dados/clientes.csv e dados/lojas.csv. Uso: python3 gerar_dados.py"""
import csv, datetime as dt, pathlib, random
random.seed(7); D = pathlib.Path("dados"); (D / "vendas").mkdir(parents=True, exist_ok=True)
UF = ["SP"] * 40 + ["RJ"] * 18 + ["MG"] * 15 + ["BA"] * 9 + ["RS"] * 9 + ["PE"] * 9
def grava(nome, cab, linhas):
    with open(D / nome, "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(cab); w.writerows(linhas)
grava("lojas.csv", ["loja_id", "cidade", "uf"], [(i, f"Cidade {i}", random.choice(UF)) for i in range(1, 301)])
grava("clientes.csv", ["cliente_id", "nome", "cpf", "uf"],
      [(i, f"Cliente {i}", f"{random.randrange(10**10, 10**11)}", random.choice(UF)) for i in range(1, 20001)])
n = 0
for k in range(60):                                                   # 60 dias, 5 mil vendas por dia
    dia = dt.date(2026, 11, 1) + dt.timedelta(k); linhas = []
    for _ in range(5000):
        n += 1; valor = round(random.lognormvariate(4, .8), 2)
        linhas.append((n, random.randint(1, 20000), random.randint(1, 300), f"{dia} {random.randrange(24):02d}:{random.randrange(60):02d}:00",
                       valor, random.choices(["PAGO", "ABERTO", "CANCELADO"], [88, 7, 5])[0]))
    if k % 20 == 0: linhas.append(linhas[0])                          # uma repetida, de propósito
    if k == 33: linhas[10] = (*linhas[10][:4], "", linhas[10][5])     # um valor vazio, de propósito
    grava(f"vendas/{dia}.csv", ["venda_id", "cliente_id", "loja_id", "ts", "valor", "situacao"], linhas)
print(f"{n} vendas, 20000 clientes e 300 lojas em {D}/")
