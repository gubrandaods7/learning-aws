"""Tema 16. Janela fixa com marca d'água, em Python puro: o mesmo raciocínio do Flink."""
eventos = [("10:01", 50), ("10:03", 30), ("10:06", 20), ("10:04", 40), ("10:08", 10), ("10:02", 25), ("10:13", 60)]
m = lambda h: int(h[:2]) * 60 + int(h[3:]); hh = lambda x: f"{x // 60:02}:{x % 60:02}"
#@ janela
JANELA, TOLERA = 5, 2                                    # minutos
abertas, marca, saida = {}, 0, []
for hora, valor in eventos:                              # na ordem em que chegaram
    t = m(hora); ini = t - t % JANELA
    if ini + JANELA <= marca:
        saida.append(f"{hora} chega: atrasado demais, descartado"); continue
    abertas[ini] = abertas.get(ini, 0) + valor
    marca = max(marca, t - TOLERA)                       # "não espero mais nada antes disto"
    saida.append(f"{hora} chega: soma na janela {hh(ini)}, marca d'água em {hh(marca)}")
    for i in sorted(abertas):
        if i + JANELA <= marca: saida.append(f"      fecha {hh(i)} a {hh(i + JANELA)}: total {abertas.pop(i)}")
#@
print("@@ janela"); print(*saida, sep="\n")
