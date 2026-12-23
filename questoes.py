"""Lê questoes/*.md. Cada questão:
  @ habilidades tema     (nos arquivos de simulado, o tema é o último termo)
  enunciado em uma linha
  + alternativa certa | por quê
  - alternativa errada | por que não
"""
import pathlib, random, re, zlib
PASTA = pathlib.Path(__file__).parent / "questoes"
def le(nome):
    r, grupo = [], ""
    for b in re.split(r"\n\s*\n", (PASTA / nome).read_text("utf-8").strip()):
        ls = [l for l in b.split("\n") if l.strip()]
        while ls and ls[0].startswith("# "): grupo = ls.pop(0)[2:].strip()
        if not ls: continue
        assert ls[0].startswith("@ "), f"{nome}: {ls[0][:80]}"
        marca = ls[0][2:].split(); hab = [m for m in marca if m[0].isdigit()]; tema = next((m for m in marca if not m[0].isdigit()), grupo)
        alt = []
        for l in ls[2:]:
            assert l[:2] in ("+ ", "- ") and l.count(" | ") == 1, f"{nome}: {l[:90]}"
            a, p = l[2:].split(" | "); alt.append([a.strip(), p.strip(), l[0] == "+"])
        n = sum(a[2] for a in alt); multi = bool(re.search(r"\((?:Escolha DUAS|Choose TWO)\.\)$", ls[1]))
        assert (n, len(alt)) == ((2, 5) if multi else (1, 4)), f"{nome}: {n} certas de {len(alt)} em {ls[1][:70]}"
        random.Random(zlib.crc32(ls[1].encode())).shuffle(alt)            # ordem fixa, mas sem padrão
        r.append(dict(q=ls[1], alt=alt, hab=hab, tema=tema, dom=int(hab[0][0])))
    return r
def misturado(nome):
    l = le(nome); random.Random(nome).shuffle(l); return l                 # domínios misturados, como na prova
TEMAS, SIM = le("temas.md"), [misturado("simulado-1.md"), misturado("simulado-2.md"), misturado("simulado-3.md")]
