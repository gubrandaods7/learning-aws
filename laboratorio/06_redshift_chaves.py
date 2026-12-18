"""Tema 6. O que a DISTKEY e a SORTKEY mudam: simulação com 1 milhão de linhas em 4 nós."""
import numpy as np
r = np.random.default_rng(7); N, NOS = 1_000_000, 4
cliente = r.zipf(1.35, N) % 200_000                                   # poucos clientes compram muito
uf = r.choice(27, N, p=np.array([.41] + [.59 / 26] * 26))             # SP tem 41% dos pedidos
pedido = np.arange(N); dia = np.sort(r.integers(0, 365, N))           # chegam em ordem de data
espalha = lambda k: (k.astype("uint64") * np.uint64(11400714819323198485) >> np.uint64(40)) % NOS
print("@@ dist")
print(f"{'DISTKEY':14}{'nó 1':>9}{'nó 2':>9}{'nó 3':>9}{'nó 4':>9}   maior ÷ média")
for nome, k in (("uf", uf), ("cliente_id", cliente), ("pedido_id", pedido)):
    c = np.bincount(espalha(k).astype(int), minlength=NOS); print(f"{nome:14}" + "".join(f"{x:9,}".replace(",", ".") for x in c) + f"{c.max() / c.mean():12.2f}".replace(".", ","))
print("@@ sort")
BLOCO = 10_000
def lidos(d): b = d.reshape(-1, BLOCO); return int(((b.min(1) <= 100) & (b.max(1) >= 94)).sum()), len(b)
for nome, d in (("SORTKEY (dia)", dia), ("sem sort key", r.permutation(dia))): a, b = lidos(d); print(f"{nome:15} lê {a:3} de {b} blocos para buscar 7 dias")
