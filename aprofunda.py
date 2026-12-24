"""Lê profundo/*.md e devolve as seções que completam a página Detalhes.

Formato de cada arquivo (NN-tema.md):
  # Grupo                     separa as seções em partes; com ^ no nome, vem antes de O essencial
  ## Título {1.1.1 2.3.4}     seção; entre chaves, as habilidades do guia da prova que ela cobre
  texto, - lista, 1. lista, | tabela | com o cabeçalho na primeira linha |
  ```sql ... ```              código pintado na linguagem indicada
  ```desenho ... ```          expressão do kit de desenho.py: fluxo(...), quadros(...), conta(...)
  ```arquivo ... ```          caminho de um arquivo do repositório, mostrado por inteiro
roteiros/*.md usa o mesmo formato, para os laboratórios na AWS e as páginas de prova.
"""
import pathlib, re
import desenho as D
PASTA = pathlib.Path(__file__).parent / "profundo"
NOS = {k: getattr(D, k) for k in ("fluxo", "quadros", "barras", "grade", "fita", "lados", "conta", "linha", "escolha", "seg", "figura", "ft", "texto", "colunas")}

def corpo(ls, onde):
    h, i = [], 0
    while i < len(ls):
        l = ls[i]
        if not l.strip(): i += 1; continue
        if l.startswith("```"):
            j = next(n for n in range(i + 1, len(ls)) if ls[n].startswith("```")); t, lang = "\n".join(ls[i + 1:j]), l[3:].strip(); i = j + 1
            try:
                if lang == "desenho": h.append(eval(t, {"__builtins__": {}}, NOS))
                elif lang == "arquivo":                            # mostra um arquivo do repositório, que é o mesmo que você roda
                    c = (PASTA.parent / t.strip()).read_text("utf-8"); h.append(D.src({"py": "python", "json": "json", "sql": "sql"}[t.strip().rsplit(".")[-1]], c) + f'<p class="arq">{t.strip()}</p>')
                else: h.append(D.src(lang, t))
            except Exception as e: raise SystemExit(f"{onde}: {e}\n{t[:300]}")
            continue
        def junta(p):
            nonlocal i; r = []
            while i < len(ls) and re.match(p, ls[i]): r.append(re.sub(p, "", ls[i], count=1).rstrip()); i += 1
            return r
        if l.startswith("|"):
            t = [[c.strip().replace("¦", "|") for c in x.strip().strip("|").split("|")] for x in junta(r"(?=\|)")]
            assert len({len(x) for x in t}) == 1, f"{onde}: tabela torta {[len(x) for x in t]} {t[0]}"
            h.append(D.tabela(t[0], t[1:]))
        elif l.startswith("- "): h.append(D.lista(*junta(r"- ")))
        elif re.match(r"\d+\. ", l): h.append(D.passos(*junta(r"\d+\. ")))
        else: h.append(f"<p>{D.rico(l.strip())}</p>"); i += 1
    return "".join(h)

def le(arq):
    """[(grupo, título, [habilidades], html)]"""
    r, grupo, tit, hab, buf = [], "", None, [], []
    def fecha():
        if tit: r.append((grupo, tit, hab, corpo(buf, f"{arq.name}: {tit}")))
    for l in arq.read_text("utf-8").split("\n"):
        dentro = sum(x.startswith("```") for x in buf) % 2
        if not dentro and l.startswith("# "): fecha(); tit, buf = None, []; grupo = l[2:].strip()
        elif not dentro and l.startswith("## "):
            fecha(); buf = []; m = re.match(r"## (.*?)(?: \{([\d. ]+)\})?$", l.strip()); tit, hab = m[1], (m[2] or "").split()
        else: buf.append(l)
    fecha(); return r
TUDO = {f.stem[3:]: le(f) for f in sorted(PASTA.glob("*.md"))}
ROTEIROS = [(f.stem, le(f)) for f in sorted((PASTA.parent / "roteiros").glob("*.md"))]
