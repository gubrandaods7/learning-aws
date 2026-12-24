#!/usr/bin/env python3
"""Gera docs/index.html a partir de temas/, detalhes/, dados/ e app/.  Uso: python3 montar.py

O site sai em português e em inglês no mesmo arquivo. A segunda língua é montada por outra execução
deste programa, com LINGUA=en, e as frases vêm de traducao/en.json (veja lingua.py)."""
import base64, html, importlib, json, os, pathlib, re, subprocess, sys, tempfile
from bs4 import BeautifulSoup
R = pathlib.Path(__file__).parent
sys.path.insert(0, str(R / "temas")); sys.path.insert(0, str(R / "exemplos")); sys.path.insert(0, str(R))
import desenho as D, lingua
from lingua import t as T, LINGUA
for m in ("a_guardar", "b_mover", "c_operar", "x1_guardar", "x2_mover", "x3_operar"): importlib.import_module(m)
from glossario import G
import aprofunda as P, questoes as Q
le = lambda p: (R / p).read_text("utf-8")
rev, cron, guia, decisoes = (json.loads(le(f"dados/{n}.json")) for n in ("revisao", "cronograma", "guia", "decisoes"))
ids = [t["id"] for t in D.TEMAS]; curto = {t["id"]: t["curto"] for t in D.TEMAS}
curto = {i: T(c) for i, c in curto.items()}
GRUPOS = [("Guardar", ids[:8]), ("Mover e processar", ids[8:17]), ("Proteger e operar", ids[17:22]), ("Revisar", ids[22:])]
GRUPOS = [(T(g), l) for g, l in GRUPOS]
ICONES = {"fundamentos": "arq store", "s3": "balde store", "iceberg": "tab store", "dynamodb": "chave store", "rds": "db store", "redshift-arquitetura": "srv store", "redshift-uso": "graf store", "vetores": "ia store",
          "migracao": "troca move", "lambda": "raio proc", "glue": "eng proc", "athena": "lupa proc", "lake-formation": "esc gov", "emr-spark": "rede proc", "kinesis": "onda move", "msk-flink": "fila move", "orquestracao": "loop move",
          "seguranca": "cad gov", "rede": "globo gov", "logs": "olho gov", "api-iac": "cod gov", "governanca": "livro gov", "sql": "cod proc", "diagnostico": "alerta bad"}
# No repositório, o material de apoio são arquivos vizinhos de docs/index.html.
# Com "python3 montar.py ARQUIVO --extras extras.json", sai uma cópia com outros endereços.
EXTRAS = {"aula": "aula-fundamentos.html", "mais": [["guia-visual.pdf", "Guia visual em PDF", "Os mesmos 24 temas em 68 páginas, para imprimir ou ler sem internet"], ["aula-fundamentos.html", "Aula interativa de fundamentos", "Exercícios passo a passo sobre formatos, partições e processamento"]]}
SAIDA = R / "docs/index.html"
if __name__ == "__main__" and "--extras" in sys.argv:
    SAIDA, EXTRAS = pathlib.Path(sys.argv[1]), json.loads(pathlib.Path(sys.argv[3]).read_text("utf-8"))
assert set(ids) == set(D.EXEMPLOS) == set(D.MAIS) == set(P.TUDO) == {q["tema"] for q in Q.TEMAS}
AVULSAS = ["mapa", "simulados", "simulado", "laboratorios", "decisoes", "servicos", "ingles", "dia"] + [n for n, _ in P.ROTEIROS]
assert len(ids) == 24 and set(ids) == set(rev) == set(ICONES)
for d in cron: assert all(t in ids or t in AVULSAS for t in d[4]), d

def quando(i): return T(rev[i]["dia"]).split(",")[0]
def ic(i): n, k = ICONES[i].split(); return f'<span class="qi k-{k}">{D.icone(n)}</span>'
OK = '<svg class="ic visto" viewBox="0 0 24 24" aria-label="' + T("estudado") + '"><path d="m5 12.500 4.500 4.500L19 7.500"/></svg>'

def prosa(bruto):
    """Detalhes: cada célula leva o nome da coluna, para a tabela virar lista no celular."""
    s = BeautifulSoup(bruto, "html.parser")
    if LINGUA != "pt":
        BL = ["p", "li", "td", "th", "h2", "h3", "h4", "figcaption", "div", "summary", "ul", "ol", "table", "pre"]
        for e in s.find_all(["p", "li", "td", "th", "h2", "h3", "h4", "figcaption", "div", "summary"]):
            if e.find(BL) or not e.get_text(strip=True): continue
            a = e.decode_contents(); b = T(re.sub(r"\s+", " ", a.strip()))
            if b != a: e.clear(); e.append(BeautifulSoup(b, "html.parser"))
        for e in s.select("pre .c"): e.string = lingua.comentario(e.get_text())
        for e in s.select("pre.res"): e.string = lingua.bloco(e.get_text())
    for t in s.find_all("table"):
        cab = [c.get_text(" ", strip=True) for c in t.select("thead th")]
        for tr in t.select("tbody tr"):
            for c, n in zip(tr.find_all("td"), cab): c["data-l"] = n
        if t.get("class") == [""] or not t.get("class"): del t["class"]
    for p in s.find_all("pre"): p["tabindex"] = "0"
    return str(s)

ABAS = [(a, T(a.capitalize())) for a in ("entender", "detalhes", "exemplos", "revisar")]
PAGS = [(i, a) for i in ids for a, _ in ABAS]; TOTAL = len(PAGS)
num = {i: k + 1 for k, i in enumerate(ids)}
end = lambda i, a: f"#{i}" + ("" if a == "entender" else f"-{a}")
SECOES, GRUPO = {}, {}                               # tema: [(número local, aba, título)]; (tema, número): parte da página

def numera(i, aba, h):
    """Numera os h3 do tema em sequência (4.1, 4.2...) e anota cada seção."""
    g = ""
    def um(m):
        nonlocal g
        if m[1]: g = m[1]; return m[0]
        l = SECOES.setdefault(i, []); k = len(l) + 1; l.append((k, aba, re.sub("<[^>]+>", "", m[2]).strip())); GRUPO[i, k] = g
        return f'<h3 id="s-{i}-{k}"><span class="num">{num[i]}.{k}</span> {m[2]}</h3>'
    return re.sub(r'<h2 class="gp">(.*?)</h2>|<h3>(.*?)</h3>', um, h, flags=re.S)
def indice(i, aba):
    h, g = "", None
    for k, a, t in SECOES[i]:
        if a != aba: continue
        if GRUPO[i, k] != g: h += ("</div>" if g is not None else "") + "<div>" + (f"<b>{GRUPO[i, k]}</b>" if GRUPO[i, k] else ""); g = GRUPO[i, k]
        h += f'<a href="#{i}-{k}"><span>{num[i]}.{k}</span>{t}</a>'
    return f'<nav class="indice" aria-label="{T("Nesta página")}">{h}</div></nav>'
def pager(i, aba):
    p = PAGS.index((i, aba)); nome = dict(ABAS)
    def lado(q, r, c):
        if not 0 <= q < TOTAL: return f'<span class="{c}"></span>'
        j, a = PAGS[q]; return f'<a class="{c}" href="{end(j, a)}"><span>{r}</span><b>{num[j]}. {curto[j]}: {nome[a]}</b></a>'
    return f'<nav class="pager" aria-label="{T("Páginas")}">{lado(p - 1, T("Anterior"), "ant")}<span class="pos">{T("Página {} de {}").format(p + 1, TOTAL)}</span>{lado(p + 1, T("Próxima"), "prx")}</nav>'

def pagina(n, t):
    i = t["id"]; r = rev[i]; grupo = next(g for g, l in GRUPOS if i in l)
    blocos = "".join(f'<div class="bloco">{f"<h3>{D.rico(a)}</h3>" if a else ""}{f"<p>{D.rico(b)}</p>" if b else ""}{c}</div>' for a, b, c in t["blocos"])
    if i == "fundamentos": blocos += f'<div class="bloco"><h3>{T("Quer praticar este tema?")}</h3><p>{T("A <a>aula interativa</a> cobre os mesmos assuntos em exercícios curtos, passo a passo.").replace("<a>", f'<a href="{EXTRAS["aula"]}">')}</p></div>'
    junta = lambda bs: "".join(f"<h3>{D.rico(a)}</h3>{D.partes(ps)}" for a, *ps in bs)
    def fundo(antes):                                # grupo com ^ no nome vem antes de O essencial
        h, g = "", None
        for gr, tit, _, c in P.TUDO[i]:
            if gr.startswith("^") != antes: continue
            gr = gr.lstrip("^")
            if gr != g: h += f'<h2 class="gp">{T(gr)}</h2>'; g = gr
            h += f"<h3>{D.rico(tit)}</h3>{c}"
        return h
    per = lambda tit, nota, itens: f'<div class="perg"><h3>{T(tit)}</h3><button type="button">{T("Mostrar todas")}</button></div><div class="rev">{f"<p class=nota>{T(nota)}</p>" if nota else ""}{itens}</div>'
    prova = "".join(f"<details><summary><span>{T(s)}</span></summary><div><b>{T(q)}</b><p>{T(p)}.</p></div></details>".replace("..</p>", ".</p>") for s, q, p in r["prova"])
    teste = "".join(f"<details><summary><span>{T(q)}</span></summary><div>{T(a)}</div></details>" for q, a in r["teste"])
    fontes = "".join(f'<li><a href="{html.escape(u)}">{T(n)}</a></li>' for n, u in r["fontes"])
    ess = prosa(le(f"detalhes/{n + 1:02d}-{i}.html")) + junta(D.MAIS[i])
    if ess.strip(): ess = '<h2 class="gp">' + T("O essencial") + "</h2>" + ess        # vazio quando o tema já foi todo desenhado em profundo/
    corpo = {"entender": blocos, "detalhes": fundo(True) + ess + fundo(False), "exemplos": junta(D.EXEMPLOS[i]),
             "revisar": f'{per("Como a prova descreve", "Leia a situação, responda de cabeça e só então abra.", prova)}{per("Teste rápido", "", teste)}<div class="perg"><h3>{T("Questões no formato da prova")}</h3></div><div class="qz" data-tema="{i}"></div><div class="perg"><h3>{T("Fontes oficiais")}</h3></div><ul class="fontes">{fontes}</ul>'}
    corpo = {a: numera(i, a, corpo[a]) for a, _ in ABAS}
    abas = "".join(f'<a href="{end(i, a)}" data-aba="{a}">{r_}</a>' for a, r_ in ABAS)
    marca = f'<button type="button" class="feitobt" aria-pressed="false">{OK.replace(" visto", "")}<span>{T("Marcar como estudado")}</span></button>'
    def aba(a):
        c = corpo[a] if a == "entender" else (indice(i, a) if a in ("detalhes", "exemplos") else "") + f'<div class="prosa corpo">{corpo[a]}</div>'
        fim = f'<p class="fim">{T("Terminou o tema {}?").format(num[i])} {marca}</p>' if a == "revisar" else ""
        return f'<div class="aba" data-aba="{a}"{"" if a == "entender" else " hidden"}>\x01{i}|{a}\x02{c}\x03{fim}{pager(i, a)}</div>'
    return f'''<section id="p-{i}" data-tema="{i}" data-kw="{html.escape(T(t["kw"]))}" hidden>
<header class="cab"><div><p class="onde">{T("Tema {} de {}, do grupo {}. Dia de estudo: {}").format(num[i], len(ids), grupo, T(r["dia"]))}</p><h1><span class="num">{num[i]}</span> {T(r["titulo"])}</h1><p class="lead">{D.rico(t["lead"])}</p></div>
{marca}</header>
<nav class="abas" aria-label="{T("Partes do tema")}">{abas}</nav>
{"".join(aba(a) for a, _ in ABAS)}
</section>'''

# ---------- glossário e links automáticos ----------
FORA = {"rds": ["snapshot"], "iceberg": ["VACUUM"], "governanca": ["VACUUM", "snapshot"], "redshift-arquitetura": ["snapshot"], "redshift-uso": ["snapshot"], "api-iac": ["snapshot", "broadcast"], "msk-flink": ["snapshot"], "kinesis": ["chave de partição"]}
FORA = {k: [T(x) for x in l] for k, l in FORA.items()}
def alvos(ancoras=None):
    """ancoras: as seções já achadas na versão em português, onde os títulos batem com o glossário."""
    r = {}
    for n, (termo, outras, tema, sec, d) in enumerate(G):
        k = ancoras[n] if ancoras else None
        if sec and not ancoras:
            k = next((k for k, a, t in SECOES[tema] if t.replace("`", "").startswith(sec)), None)
            assert k, f"glossário: {termo} aponta para '{sec}', que não existe em {tema}: {[t for _, _, t in SECOES[tema]]}"
        r[T(termo)] = (tema, k, T(d), [T(termo), *map(T, outras)])
    return r
def liga(s, A):
    """Liga a primeira aparição de cada termo à página que o explica. Serviço: uma vez por página. Conceito: uma vez por seção."""
    formas = {f: t for t, (_, _, _, fs) in A.items() for f in fs}
    formas |= {f[0].upper() + f[1:]: t for f, t in list(formas.items()) if f[0].islower()}
    rx = re.compile(r"(?<![\w/.\-])(" + "|".join(re.escape(f) for f in sorted(formas, key=len, reverse=True)) + r")(?![\w/\-]|\.\w)")
    PULA = {"a", "pre", "svg", "h1", "h2", "h3", "h4", "button", "summary", "nav", "th", "figcaption"}
    total = 0
    def parte(m):
        nonlocal total
        i, aba, h = m[1], m[2], m[3]; out, pilha, pag, sec = [], [], set(), set()
        for tk in re.split(r"(<[^>]+>)", h):
            if tk.startswith("<"):
                nome = re.match(r"</?([\w-]+)", tk)[1].lower()
                if nome == "h3" and tk[1] != "/": sec = set()
                if tk[1] == "/":
                    while pilha and pilha.pop() != nome: pass
                elif not tk.endswith("/>") and nome not in ("br", "col", "img", "input"): pilha.append(nome)
                out.append(tk); continue
            if not tk.strip() or PULA & set(pilha): out.append(tk); continue
            cod = "code" in pilha
            def troca(x):
                nonlocal total
                if cod and x[0] != tk.strip(): return x[0]
                t = formas[x[1]]; tema, k, d, _ = A[t]
                if t in FORA.get(i, ()) or t in sec or (not k and t in pag) or len(sec) >= 7: return x[0]
                if tema == i and (not k or next(a for q, a, _ in SECOES[i] if q == k) == aba): return x[0]
                sec.add(t); pag.add(t); total += 1
                return f'<a class="t" href="#{tema}{f"-{k}" if k else ""}" data-g="{html.escape(t)}">{x[0]}</a>'
            out.append(rx.sub(troca, tk))
        return "".join(out)
    s = re.sub(r"\x01([\w-]+)\|(\w+)\x02(.*?)\x03", parte, s, flags=re.S)
    return s, total
def glossario(A):
    import unicodedata
    chave = lambda t: unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()
    h, letra = "", ""
    for t in sorted(A, key=chave):
        tema, k, d, fs = A[t]; l = chave(t)[0].upper()
        if l != letra: h += ("</div>" if letra else "") + f'<div class="letra"><h2>{l}</h2>'; letra = l
        h += f'<div class="vb"><b>{t}</b><p>{d}</p><a href="#{tema}{f"-{k}" if k else ""}"><span>{num[tema]}{f".{k}" if k else ""}</span> {curto[tema]}</a></div>'
    return f'<section id="p-glossario" hidden><h1>{T("Glossário")}</h1><p class="lead">{T("{} termos. Nas páginas, eles aparecem sublinhados com pontinhos: clique em um deles para ir à página que explica. No computador, basta passar o mouse para ver a definição.").format(len(A))}</p><div class="glos">{h}</div></div></section>'

# ---------- prova e prática ----------
def em_partes(id, secoes):
    """Corpo de uma página avulsa. Cada seção ganha um endereço: #lab-1-3."""
    h, g = "", None
    for k, (gr, tit, _, c) in enumerate(secoes, 1):
        if gr != g and len({x[0] for x in secoes}) > 1: h += f'<h2 class="gp">{T(gr)}</h2>'
        g = gr; h += f'<h3 id="s-{id}-{k}">{D.rico(tit)}</h3>{c}'
    return f'<div class="prosa corpo">{h}</div>'
def avulsa(id, titulo, lead, corpo, onde="", botao="", attr=""):
    titulo, lead = T(titulo), T(lead)
    return f'''<section id="p-{id}" class="avulsa" data-nome="{html.escape(titulo)}"{attr} hidden><header class="cab"><div>{f'<p class="onde">{onde}</p>' if onde else ""}<h1>{titulo}</h1><p class="lead">{lead}</p></div>{botao}</header>{corpo}</section>'''
LAB = {n: dict(titulo=T(s[0][0]), secoes=s) for n, s in P.ROTEIROS}
for d in cron:
    if d[4] and d[4][0] in LAB: LAB[d[4][0]]["dia"] = T("{1}/{0}").format(T(['jan', 'fev', 'mar'][int(d[0][5:7]) - 1]), int(d[0][8:]))
LAB["lab-0"]["dia"] = T("antes de 16/jan")
def laboratorios():
    ns = list(LAB); r = ""
    def lado(k, c, t): return f'<a class="{c}" href="#{ns[k]}"><span>{t}</span><b>{T("Antes de começar") if not k else f"Lab {k}"}: {LAB[ns[k]]["titulo"]}</b></a>' if 0 <= k < len(ns) else f'<span class="{c}"></span>'
    for k, (n, l) in enumerate(LAB.items()):
        bt = f'<button type="button" class="feitobt" aria-pressed="false">{OK.replace(" visto", "")}<span>{T("Marcar como feito")}</span></button>'
        corpo = em_partes(n, l["secoes"]) + f'<p class="fim">{T("Terminou?")} {bt}</p><nav class="pager" aria-label="{T("Laboratórios")}">{lado(k - 1, "ant", T("Anterior"))}<a class="pos" href="#laboratorios">{T("Todos os laboratórios")}</a>{lado(k + 1, "prx", T("Próximo"))}</nav>'
        r += avulsa(n, l["titulo"], "Na sua conta da AWS, com os comandos prontos para copiar.", corpo, f'{T("Antes do Lab 1") if not k else T("Laboratório {} de 7").format(k)}. {T("Dia de estudo: {}").format(l["dia"])}', bt, f' data-lab="{n}"')
    itens = "".join(f'<a href="#{n}" data-id="{n}"><b><span class="num">{k}</span> {l["titulo"]}</b>{OK}<small>{l["dia"]}</small></a>' for k, (n, l) in enumerate(LAB.items()))
    nota = "<p>" + T("Os programas e comandos estão na pasta <code>laboratorio/aws</code> do repositório. Passei os comandos pelo simulador moto e rodei a lógica dos programas com os mesmos dados, mas <b>não</b> os executei em uma conta real da AWS. Se algo falhar, a mensagem de erro é o começo da aula.") + "</p><p>" + T("Quer treinar sem conta? A pasta <code>laboratorio/</code> tem 24 programas que rodam no seu computador, um por tema.") + "</p>"
    return avulsa("laboratorios", "Laboratórios", "Sete práticas na AWS. Juntas, formam um pipeline completo, que também serve de projeto para o currículo.", f'<div class="lista grupo"><h3>{T("Na ordem")}</h3><div>{itens}</div></div><div class="prosa corpo">{nota}</div>') + r

PESO = {"1": 34, "2": 26, "3": 22, "4": 18}; DOM = {"1": "Ingerir e transformar", "2": "Guardar dados", "3": "Operar e monitorar", "4": "Segurança e governança"}
DOM = {k: T(v) for k, v in DOM.items()}
def mapa_da_prova():
    onde = {}
    limpo = lambda t: re.sub("<[^>]+>", "", D.rico(t)).strip()
    for i in ids:
        for _, tit, hab, _ in P.TUDO[i]:
            k = next(k for k, a, t in SECOES[i] if a == "detalhes" and t == limpo(tit) and GRUPO[i, k] != T("O essencial"))
            for x in hab: onde.setdefault(x, []).append((f"{i}-{k}", f"{num[i]}.{k}", f"{curto[i]}: {limpo(tit)}"))
    for n, l in LAB.items():
        for k, (_, tit, hab, _) in enumerate(l["secoes"], 1):
            for x in hab: onde.setdefault(x, []).append((f"{n}-{k}", f"Lab {n[4:]}", f"{l['titulo']}: {limpo(tit)}"))
    todas = [f"{t}.{n}" for t, (_, l) in guia.items() for n in range(1, len(l) + 1)]
    assert len(todas) == 120 and set(todas) == set(onde), set(todas) ^ set(onde)
    assert set(todas) == {x for q in sum(Q.SIM, Q.TEMAS) for x in q["hab"]}, "habilidade sem questão"
    h = ""
    for d in DOM:
        h += f'<div class="dom"><h2>{d}. {DOM[d]}</h2><p>{T("{}% da nota").format(PESO[d])}</p></div>'
        for t, (nome, l) in guia.items():
            if t[0] != d: continue
            h += f'<div class="tar"><h3>{t} {T(nome)}</h3>'
            for n, x in enumerate(l, 1):
                c = f"{t}.{n}"; ls = sorted(onde[c], key=lambda o: o[1].startswith("Lab"))
                h += f'<div class="hab"><label><input type="checkbox" data-hab="{c}"><span class="num">{c}</span> {T(x)}</label><div>' + "".join(f'<a href="#{u}" title="{html.escape(tt)}">{r}</a>' for u, r, tt in ls[:6]) + "</div></div>"
            h += "</div>"
    alvo = "".join(f'<div data-alvo="{a}"><span>{T(n)}</span><i><u></u></i><b></b></div>' for a, n in (("temas", "Temas estudados"), ("guia", "Itens do guia que você explica sozinho"), ("labs", "Laboratórios feitos"), ("sim1", "Simulado 1, melhor resultado"), ("sim2", "Simulado 2, em inglês")))
    lead = "As 120 habilidades do guia oficial, cada uma ligada às seções que a explicam. Marque só o que você consegue explicar em voz alta, sem olhar."
    return avulsa("mapa", "Mapa da prova", lead, f'<div class="pronto"><h2>{T("Estou pronto?")}</h2>{alvo}<p id="veredito"></p></div>{h}<p class="nota" style="margin-top:40px">{T("Resumo próprio do <a>guia oficial da DEA-C01</a>, versão 1.2.").replace("<a>", '<a href="https://docs.aws.amazon.com/aws-certification/latest/data-engineer-associate-01/data-engineer-associate-01.html">')}</p>')
def decide():
    h, g = "", None
    for c in dict.fromkeys(d[0] for d in decisoes): h += f'<h3 id="s-decisoes-{len(re.findall("<h3", h)) + 1}">{T(c)}</h3>' + D.tabela(("Se a questão diz", "Pense em", "Por que não a outra"), [d[1:] for d in decisoes if d[0] == c])
    return avulsa("decisoes", "Tabela de decisões", T("{} sinais de enunciado e a resposta que eles costumam pedir. Cubra a coluna do meio e tente de cabeça.").format(len(decisoes)), f'<div class="prosa corpo">{h}</div>')
def praticar():
    return (mapa_da_prova() + avulsa("simulados", "Questões e simulados", T("{} questões originais, escritas a partir do guia oficial. Cada alternativa explica por que está certa ou errada.").format(len(Q.TEMAS) + sum(map(len, Q.SIM))), '<div id="cartoes"></div>')
            + '<section id="p-simulado" class="avulsa" data-nome="' + T("Simulado") + '" hidden></section>' + laboratorios() + decide()
            + avulsa("servicos", "Serviços da prova", "Os 75 serviços que o guia oficial coloca na prova, para que cada um serve e onde estudar. No fim, os que ficam de fora.", em_partes("servicos", P.le(R / "paginas/servicos.md")))
            + avulsa("ingles", "Inglês da prova", "A prova não existe em português. O vocabulário é pequeno e se repete: este aqui cobre quase tudo.", em_partes("ingles", P.le(R / "paginas/ingles.md")))
            + avulsa("dia", "Dia da prova", "Formato, ritmo e o que fazer quando travar.", em_partes("dia", P.le(R / "paginas/dia.md"))))
def banco():
    um = lambda q: dict(q=D.rico(q["q"]), a=[[D.rico(a), D.rico(p), int(c)] for a, p, c in q["alt"]], t=q["tema"], d=q["dom"], h=q["hab"])
    for q in Q.SIM[1] + Q.SIM[2]: lingua.PRONTAS.update((q["q"], *(a for a, p, c in q["alt"])))      # estes já são em inglês
    return dict(temas=[um(q) for q in Q.TEMAS], sim=[[um(q) for q in s] for s in Q.SIM])

def mapa():
    h = lambda i: "#" + i
    n = {"rd": (0, 0, "db", "Bancos", "RDS, Aurora", "n", h("rds")), "dy": (0, 1, "app", "Aplicações", "DynamoDB", "n", h("dynamodb")), "ap": (0, 2, "cod", "APIs", "suas e de fora", "n", h("api-iac")),
         "dm": (1, 0, "troca", "Migração", "DMS, DataSync", "move", h("migracao")), "ki": (1, 1, "onda", "Kinesis", "e Firehose", "move", h("kinesis")), "ms": (1, 2, "fila", "Kafka", "MSK e Flink", "move", h("msk-flink")),
         "fo": (2, 0, "arq", "Formatos", "Parquet", "store", h("fundamentos")), "s3": (2, 1, "balde", "S3", "data lake", "store", h("s3")), "ib": (2, 2, "tab", "Iceberg", "S3 Tables", "store", h("iceberg")),
         "gl": (3, 0, "eng", "Glue", "ETL e catálogo", "proc", h("glue")), "em": (3, 1, "rede", "EMR", "e Spark", "proc", h("emr-spark")), "la": (3, 2, "raio", "Lambda", "e Batch", "proc", h("lambda")),
         "at": (4, 0, "lupa", "Athena", "SQL no S3", "store", h("athena")), "re": (4, 1, "srv", "Redshift", "warehouse", "store", h("redshift-arquitetura")), "ve": (4, 2, "ia", "Vetores", "e Bedrock", "store", h("vetores")),
         "or": (0, 3.55, "loop", "Orquestrar", "Step Functions", "gov", h("orquestracao")), "lf": (1, 3.55, "esc", "Permissões", "Lake Formation", "gov", h("lake-formation")), "se": (2, 3.55, "cad", "Segurança", "IAM e KMS", "gov", h("seguranca")),
         "rn": (3, 3.55, "globo", "Rede", "VPC", "gov", h("rede")), "lo": (4, 3.55, "olho", "Monitorar", "CloudWatch", "gov", h("logs"))}
    pe = {**n, **{k: (c, l, *n[k][2:]) for k, (c, l) in {"or": (5, 0), "lf": (5, 1), "se": (5, 2), "rn": (5.72, .5), "lo": (5.72, 1.5)}.items()}}
    g = [("Origem", ["rd", "dy", "ap"], "n"), ("Trazer", ["dm", "ki", "ms"], "move"), ("Guardar", ["fo", "s3", "ib"], "store"), ("Transformar", ["gl", "em", "la"], "proc"), ("Consultar", ["at", "re", "ve"], "store"), ("Vale para o caminho inteiro", ["or", "lf", "se", "rn", "lo"], "gov")]
    return D.fluxo(n, ["dy>ki", "ki>s3", "s3>em", "em>re"], "", g, w=160, gx=58, gy=12, pe=dict(nos=pe, gyp=62))

PRATICA = [("mapa", "Mapa da prova", "As 120 habilidades do guia oficial e o painel que diz se você está pronto"), ("simulados", "Questões e simulados", "Treino por assunto e três simulados de 65 questões, dois deles em inglês"), ("laboratorios", "Laboratórios", "Sete práticas na sua conta da AWS, passo a passo"),
           ("decisoes", "Tabela de decisões", "O sinal na questão e a resposta que ele pede"), ("servicos", "Serviços da prova", "Os 75 serviços que caem, onde estudar cada um e o que fica de fora"), ("ingles", "Inglês da prova", "As frases que se repetem e o que cada uma quer"), ("dia", "Dia da prova", "Formato, ritmo e o que fazer quando travar")]
ICP = {"mapa": "ok", "simulados": "graf", "laboratorios": "eng", "decisoes": "tag", "servicos": "caixa", "ingles": "globo", "dia": "sino"}
def so_com_o_site():
    sb = "https://skillbuilder.aws/"
    t = D.tabela(("No calendário", "Usando só este site"), [
        ("Ler o guia oficial", "Leia o Mapa da prova: são as 120 habilidades do guia, em português"),
        ("Aula", "Abra o tema do dia: Entender, depois Detalhes e Exemplos. Feche com as questões de Revisar"),
        ("Questões de um assunto", "Treino sorteado, em Questões e simulados"),
        ("Pré-teste oficial", "Exige assinatura do Skill Builder. No lugar, faça dois treinos sorteados de cada domínio e guarde os simulados para o fim"),
        ("Tutorials Dojo por domínio", "Treino sorteado, com o filtro do domínio"),
        ("Simulado 1", "Simulado 1 do site, em português"),
        ("Simulado 2", "Simulado 2 do site, em inglês"),
        ("Simulado 3", "Simulado 3 do site, em inglês, com questões inéditas"),
        ("Simulado 4", "Refaça o simulado em que foi pior. A nota sai inflada, porque você já viu as questões: olhe só o que errou de novo")])
    return f'''<div class="prosa" style="margin-top:56px"><h2>{T("Só com este site")}</h2><p>{T("O calendário cita aulas e simulados de fora. Se você não os tem, troque assim:")}</p>{t}<p>{T("Vale abrir uma exceção: as <a>20 questões oficiais da AWS</a>. São gratuitas, em inglês e comentadas, e pedem só uma conta no Skill Builder. Como foram escritas por quem faz a prova, são a melhor forma de conferir se o que você estudou aqui basta.").replace("<a>", f'<a href="{sb}learn/2JS5H1Z9KP/official-practice-question-set-aws-certified-data-engineer--associate-deac01--english/VX268Y5VBA">')} {T("O <a>pré-teste e o simulado oficial completo</a>, na mesma plataforma, são pagos por assinatura.").replace("<a>", f'<a href="{sb}category/exam-prep/data-engineer-associate-DEA-C01">')}</p></div>'''
def inicio():
    legenda = "".join(f'<span class="k-{k}"><i></i>{T(t)}</span>' for k, t in (("proc", "processa"), ("store", "guarda"), ("move", "movimenta"), ("gov", "governa"), ("bad", "problema"), ("n", "neutro")))
    lista = "".join(f'<div class="grupo"><h3>{g}</h3><div>' + "".join(f'<a href="#{i}" data-id="{i}">{ic(i)}<b><span class="num">{num[i]}</span> {curto[i]}</b>{OK}<small>{quando(i)}</small></a>' for i in l) + "</div></div>" for g, l in GRUPOS)
    return f'''<section id="p-hoje">
<h1 id="titulo">AWS Data Engineer</h1><p class="lead" id="sub">{T("24 temas para a prova de 20 de março de 2027.")}</p>
<a class="feitobt cont" id="cont" href="#fundamentos">{T("Começar pela página 1")}</a>
<div class="prox" id="prox"></div>
<div class="prog"><span id="quantos"></span><div id="prog" aria-hidden="true">{"".join(f'<i data-t="{i}"></i>' for i in ids)}</div><a href="#calendario">{T("Ver calendário")}</a></div>
<div class="parte"><h2>{T("O caminho do dado")}</h2><p>{T("Quase toda questão da prova cabe em algum ponto deste desenho. Clique em uma caixa para abrir o tema.")}</p>{mapa()}
<div class="legenda">{legenda}</div></div>
<div class="parte"><h2>{T("Os 24 temas")}</h2><p>{T("Estude na ordem dos números. Cada tema tem quatro páginas: entender, detalhes, exemplos e revisar. A data é a do seu calendário.")}</p><div style="margin-top:20px">{lista}</div></div>
<div class="parte"><h2>{T("Praticar e se preparar")}</h2><div class="mais">{"".join(f'<a href="#{u}"><b>{T(n)}</b><p>{T(x)}</p></a>' for u, n, x in PRATICA)}</div></div>
<div class="parte"><h2>{T("Para usar junto")}</h2><div class="mais">{"".join(f'<a href="{u}"><b>{T(n)}</b><p>{T(x)}</p></a>' for u, n, x in EXTRAS["mais"])}</div></div>
</section>'''

def lado_da_lingua(ancoras=None):
    """Tudo o que muda com a língua: o miolo da página e os dados que o app.js lê."""
    menu = f'<a href="#hoje" data-p="hoje">{D.icone("rel")}<span>{T("Hoje")}</span></a><a href="#calendario" data-p="calendario">{D.icone("tab")}<span>{T("Calendário")}</span></a><a href="#glossario" data-p="glossario">{D.icone("livro")}<span>{T("Glossário")}</span></a><h2>{T("Praticar")}</h2>' + "".join(f'<a href="#{u}" data-p="{u}">{D.icone(ICP[u])}<span>{T(n)}</span></a>' for u, n, x in PRATICA) + "".join(f"<h2>{g}</h2>" + "".join(f'<a href="#{i}" data-p="{i}" data-id="{i}"><i>{num[i]}</i><span>{curto[i]}</span>{OK}</a>' for i in l) for g, l in GRUPOS)
    cal = f'<section id="p-calendario" hidden><h1>{T("Calendário")}</h1><p class="lead">{T("De 4 de janeiro a 20 de março de 2027. Os dias sublinhados abrem o tema. No fim da página está o que fazer se você estuda só por aqui.")}</p><div id="dias"></div>' + so_com_o_site() + '</section>'
    temas = "\n".join(pagina(n, t) for n, t in enumerate(D.TEMAS)); A = alvos(ancoras); temas, ligados = liga(temas, A)
    gl = {t: [d, f"{tema}{f'-{k}' if k else ''}", f"{num[tema]}{f'.{k}' if k else ''} {curto[tema]}"] for t, (tema, k, d, _f) in A.items()}
    textos = {s: T(s) for s in dict.fromkeys(json.loads(f'"{x}"') for x in re.findall(r'\bT\("((?:[^"\\]|\\.)*)"', le("app/app.js") + le("app/prova.js")))}
    return dict(menu=menu, miolo="\n".join((inicio(), cal + glossario(A), temas, praticar())), questoes=banco(), cronograma=[[d, T(a), h, T(b), l] for d, a, h, b, l in cron], termos=gl, textos=textos,
                ancoras=[k for _t, k, _d, _f in A.values()], ligados=ligados, falta=list(lingua.FALTA))
def confere(s, nome):
    links = set(re.findall(r'href="#([\w-]+)"', s)); bons = set(ids) | {end(i, a)[1:] for i, a in PAGS} | {f"{i}-{k}" for i in ids for k, a, t in SECOES[i]} | {"hoje", "calendario", "glossario"} | set(AVULSAS) | set(re.findall(r'id="s-([\w-]+)"', s))
    assert links <= bons, (nome, links - bons)
def monta():
    f64 = lambda p: base64.b64encode((R / p).read_bytes()).decode()
    fonte = lambda n, p, w: f'@font-face{{font-family:"{n}";src:url(data:font/woff2;base64,{f64(p)}) format("woff2");font-weight:{w};font-display:swap}}'
    fontes = "\n".join([fonte("Instrument Sans", "app/fontes/instrument-sans.woff2", "400 700"), fonte("IBM Plex Mono", "app/fontes/plex-mono-400.woff2", "400"), fonte("IBM Plex Mono", "app/fontes/plex-mono-600.woff2", "600")])
    trocas = "\n".join(f"@container (max-width:{w}px){{.t{w}>.lado{{display:none}}.t{w}>.pe{{display:block}}}}" for w in range(400, 1001, 50))
    pt = lado_da_lingua()
    with tempfile.TemporaryDirectory() as tmp:           # a mesma página, em inglês
        arq = pathlib.Path(tmp) / "en.json"; arq.write_text(json.dumps([pt["ancoras"], EXTRAS]), "utf-8")
        subprocess.run([sys.executable, str(R / "montar.py"), "--parte", str(arq)], env={**os.environ, "LINGUA": "en", "PYTHONIOENCODING": "utf-8"}, check=True)
        en = json.loads(arq.read_text("utf-8"))
    idset = lambda p: re.findall(r' id="([\w-]+)"', p["menu"] + p["miolo"])
    assert idset(pt) == idset(en), "as duas línguas têm de ter as mesmas seções"
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")
    dados = "\n".join(f'<script type="application/json" id="{n}-{l}">{js(p[n])}</script>' for l, p in (("pt", pt), ("en", en)) for n in ("cronograma", "questoes", "termos", "textos"))
    troca = {"fontes": fontes, "estilo": le("app/estilo.css").replace("/*TROCAS*/", trocas), "setas": D.SETAS, "ic_lupa": D.icone("lupa"), "menu": pt["menu"], "miolo": pt["miolo"], "menu_en": en["menu"], "miolo_en": en["miolo"],
             "dados": dados, "app": le("app/app.js").replace("/*PROVA*/", le("app/prova.js"))}
    s = re.sub(r"\{\{(\w+)\}\}", lambda m: troca[m[1]], le("app/modelo.html"))
    confere(pt["menu"] + pt["miolo"], "pt"); confere(en["menu"] + en["miolo"], "en")
    SAIDA.parent.mkdir(exist_ok=True); SAIDA.write_text(s, "utf-8")
    print(f"{SAIDA.name}: {len(s) / 1024:.0f} KB, {len(ids)} temas, {sum(map(len, SECOES.values()))} seções, {pt['ligados']} termos ligados em português e {en['ligados']} em inglês")
    lista = R / "traducao/falta.txt"
    if en["falta"]: lista.write_text("\n".join(f"{n}|{x}".replace("\n", "⏎") for n, x in enumerate(en["falta"], 1)), "utf-8"); print(f"Sem tradução: {len(en['falta'])} frases, em traducao/falta.txt. Veja lingua.py.")
    elif lista.exists(): lista.unlink()
if __name__ == "__main__":
    if "--parte" in sys.argv:
        arq = pathlib.Path(sys.argv[2]); ancoras, extras = json.loads(arq.read_text("utf-8")); EXTRAS.update(extras)
        arq.write_text(json.dumps(lado_da_lingua(ancoras), ensure_ascii=False), "utf-8")
    else: monta()
