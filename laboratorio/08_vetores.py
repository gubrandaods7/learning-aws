"""Tema 8. Cortar texto em pedaços e buscar por proximidade, com as contas à mostra."""
import numpy as np
#@ pedacos
def pedacos(texto, tamanho=12, sobra=3):
    p = texto.split()
    return [" ".join(p[i:i + tamanho]) for i in range(0, max(1, len(p) - sobra), tamanho - sobra)]
#@
t = ("O cliente pode encerrar a assinatura a qualquer momento pelo aplicativo. O valor pago no mês não volta, "
     "mas o acesso continua até o último dia do ciclo.")
print("@@ pedacos")
for i, p in enumerate(pedacos(t), 1): print(i, p)
# Vetores de brinquedo com 3 posições de significado claro: cancelar, pagar, entregar.
doc = {"encerramento de assinatura": (.9, .3, 0), "segunda via do boleto": (.1, .9, .1), "prazo de entrega": (0, .1, .9), "reembolso após cancelar": (.7, .6, .1)}
q = np.array((.95, .2, .05))                                    # "como cancelo meu plano?"
#@ cosseno
def cosseno(a, b): return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))
perto = sorted(((cosseno(q, np.array(v)), nome) for nome, v in doc.items()), reverse=True)
#@
print("@@ cosseno")
for s, n in perto: print(f"{s:.3f}  {n}".replace(".", ",", 1))
