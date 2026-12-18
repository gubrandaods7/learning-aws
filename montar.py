#!/usr/bin/env python3
"""Gera docs/index.html a partir de temas/, detalhes/, dados/ e app/.  Uso: python3 montar.py"""
import base64, html, importlib, json, pathlib, re, sys
from bs4 import BeautifulSoup
R = pathlib.Path(__file__).parent
sys.path.insert(0, str(R / "temas")); sys.path.insert(0, str(R / "exemplos")); sys.path.insert(0, str(R))
import desenho as D
for m in ("a_guardar", "b_mover", "c_operar", "x1_guardar", "x2_mover", "x3_operar"): importlib.import_module(m)
from glossario import G
le = lambda p: (R / p).read_text("utf-8")
rev, cron = json.loads(le("dados/revisao.json")), json.loads(le("dados/cronograma.json"))
ids = [t["id"] for t in D.TEMAS]; curto = {t["id"]: t["curto"] for t in D.TEMAS}
GRUPOS = [("Guardar", ids[:8]), ("Mover e processar", ids[8:17]), ("Proteger e operar", ids[17:22]), ("Revisar", ids[22:])]
ICONES = {"fundamentos": "arq store", "s3": "balde store", "iceberg": "tab store", "dynamodb": "chave store", "rds": "db store", "redshift-arquitetura": "srv store", "redshift-uso": "graf store", "vetores": "ia store",
          "migracao": "troca move", "lambda": "raio proc", "glue": "eng proc", "athena": "lupa proc", "lake-formation": "esc gov", "emr-spark": "rede proc", "kinesis": "onda move", "msk-flink": "fila move", "orquestracao": "loop move",
          "seguranca": "cad gov", "rede": "globo gov", "logs": "olho gov", "api-iac": "cod gov", "governanca": "livro gov", "sql": "cod proc", "diagnostico": "alerta bad"}
# No repositório, o material de apoio são arquivos vizinhos de docs/index.html.
# Com "python3 montar.py ARQUIVO --extras extras.json", sai uma cópia com outros endereços.
EXTRAS = {"aula": "aula-fundamentos.html", "mais": [["guia-visual.pdf", "Guia visual em PDF", "Os mesmos 24 temas em 68 páginas, para imprimir ou ler sem internet"], ["aula-fundamentos.html", "Aula interativa de fundamentos", "Exercícios passo a passo sobre formatos, partições e processamento"]]}
SAIDA = R / "docs/index.html"
if __name__ == "__main__" and len(sys.argv) > 3:
    SAIDA, EXTRAS = pathlib.Path(sys.argv[1]), json.loads(pathlib.Path(sys.argv[3]).read_text("utf-8"))
assert set(ids) == set(D.EXEMPLOS) == set(D.MAIS)
assert len(ids) == 24 and set(ids) == set(rev) == set(ICONES)
for d in cron: assert all(t in ids for t in d[4]), d

def quando(i): return rev[i]["dia"].split(",")[0]
def ic(i): n, k = ICONES[i].split(); return f'<span class="qi k-{k}">{D.icone(n)}</span>'
OK = '<svg class="ic visto" viewBox="0 0 24 24" aria-label="estudado"><path d="m5 12.500 4.500 4.500L19 7.500"/></svg>'

def prosa(bruto):
    """Detalhes: cada célula leva o nome da coluna, para a tabela virar lista no celular."""
    s = BeautifulSoup(bruto, "html.parser")
    for t in s.find_all("table"):
        cab = [c.get_text(" ", strip=True) for c in t.select("thead th")]
        for tr in t.select("tbody tr"):
            for c, n in zip(tr.find_all("td"), cab): c["data-l"] = n
        if t.get("class") == [""] or not t.get("class"): del t["class"]
    for p in s.find_all("pre"): p["tabindex"] = "0"
    return str(s)

ABAS = [("entender", "Entender"), ("detalhes", "Detalhes"), ("exemplos", "Exemplos"), ("revisar", "Revisar")]
PAGS = [(i, a) for i in ids for a, _ in ABAS]; TOTAL = len(PAGS)
num = {i: k + 1 for k, i in enumerate(ids)}
end = lambda i, a: f"#{i}" + ("" if a == "entender" else f"-{a}")
SECOES = {}                                          # tema: [(número local, aba, título)]

def numera(i, aba, h):
    """Numera os h3 do tema em sequência (4.1, 4.2...) e anota cada seção."""
    def um(m):
        l = SECOES.setdefault(i, []); k = len(l) + 1; l.append((k, aba, re.sub("<[^>]+>", "", m[1]).strip()))
        return f'<h3 id="s-{i}-{k}"><span class="num">{num[i]}.{k}</span> {m[1]}</h3>'
    return re.sub(r"<h3>(.*?)</h3>", um, h, flags=re.S)
def indice(i, aba): return '<nav class="indice" aria-label="Nesta página">' + "".join(f'<a href="#{i}-{k}"><span>{num[i]}.{k}</span>{t}</a>' for k, a, t in SECOES[i] if a == aba) + "</nav>"
def pager(i, aba):
    p = PAGS.index((i, aba)); nome = dict(ABAS)
    def lado(q, r, c):
        if not 0 <= q < TOTAL: return f'<span class="{c}"></span>'
        j, a = PAGS[q]; return f'<a class="{c}" href="{end(j, a)}"><span>{r}</span><b>{num[j]}. {curto[j]}: {nome[a]}</b></a>'
    return f'<nav class="pager" aria-label="Páginas">{lado(p - 1, "Anterior", "ant")}<span class="pos">Página {p + 1} de {TOTAL}</span>{lado(p + 1, "Próxima", "prx")}</nav>'

def pagina(n, t):
    i = t["id"]; r = rev[i]; grupo = next(g for g, l in GRUPOS if i in l)
    blocos = "".join(f'<div class="bloco">{f"<h3>{D.rico(a)}</h3>" if a else ""}{f"<p>{D.rico(b)}</p>" if b else ""}{c}</div>' for a, b, c in t["blocos"])
    if i == "fundamentos": blocos += f'<div class="bloco"><h3>Quer praticar este tema?</h3><p>A <a href="{EXTRAS["aula"]}">aula interativa</a> cobre os mesmos assuntos em exercícios curtos, passo a passo.</p></div>'
    junta = lambda bs: "".join(f"<h3>{D.rico(a)}</h3>{D.partes(ps)}" for a, *ps in bs)
    per = lambda tit, nota, itens: f'<div class="perg"><h3>{tit}</h3><button type="button">Mostrar todas</button></div><div class="rev">{f"<p class=nota>{nota}</p>" if nota else ""}{itens}</div>'
    prova = "".join(f"<details><summary><span>{s}</span></summary><div><b>{q}</b><p>{p}.</p></div></details>".replace("..</p>", ".</p>") for s, q, p in r["prova"])
    teste = "".join(f"<details><summary><span>{q}</span></summary><div>{a}</div></details>" for q, a in r["teste"])
    fontes = "".join(f'<li><a href="{html.escape(u)}">{n}</a></li>' for n, u in r["fontes"])
    corpo = {"entender": blocos, "detalhes": prosa(le(f"detalhes/{n + 1:02d}-{i}.html")) + junta(D.MAIS[i]), "exemplos": junta(D.EXEMPLOS[i]),
             "revisar": f'{per("Como a prova descreve", "Leia a situação, responda de cabeça e só então abra.", prova)}{per("Teste rápido", "", teste)}<div class="perg"><h3>Fontes oficiais</h3></div><ul class="fontes">{fontes}</ul>'}
    corpo = {a: numera(i, a, corpo[a]) for a, _ in ABAS}
    abas = "".join(f'<a href="{end(i, a)}" data-aba="{a}">{r_}</a>' for a, r_ in ABAS)
    marca = f'<button type="button" class="feitobt" aria-pressed="false">{OK.replace(" visto", "")}<span>Marcar como estudado</span></button>'
    def aba(a):
        c = corpo[a] if a == "entender" else (indice(i, a) if a in ("detalhes", "exemplos") else "") + f'<div class="prosa corpo">{corpo[a]}</div>'
        fim = f'<p class="fim">Terminou o tema {num[i]}? {marca}</p>' if a == "revisar" else ""
        return f'<div class="aba" data-aba="{a}"{"" if a == "entender" else " hidden"}>\x01{i}|{a}\x02{c}\x03{fim}{pager(i, a)}</div>'
    return f'''<section id="p-{i}" data-tema="{i}" data-kw="{html.escape(t["kw"])}" hidden>
<header class="cab"><div><p class="onde">Tema {num[i]} de {len(ids)}, do grupo {grupo}. Dia de estudo: {r["dia"]}</p><h1><span class="num">{num[i]}</span> {r["titulo"]}</h1><p class="lead">{D.rico(t["lead"])}</p></div>
{marca}</header>
<nav class="abas" aria-label="Partes do tema">{abas}</nav>
{"".join(aba(a) for a, _ in ABAS)}
</section>'''

# ---------- glossário e links automáticos ----------
FORA = {"rds": ["snapshot"], "iceberg": ["VACUUM"], "governanca": ["VACUUM", "snapshot"], "redshift-arquitetura": ["snapshot"], "redshift-uso": ["snapshot"], "api-iac": ["snapshot", "broadcast"], "msk-flink": ["snapshot"], "kinesis": ["chave de partição"]}
def alvos():
    r = {}
    for termo, outras, tema, sec, d in G:
        k = None
        if sec:
            k = next((k for k, a, t in SECOES[tema] if t.replace("`", "").startswith(sec)), None)
            assert k, f"glossário: {termo} aponta para '{sec}', que não existe em {tema}: {[t for _, _, t in SECOES[tema]]}"
        r[termo] = (tema, k, d, [termo, *outras])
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
    return f'<section id="p-glossario" hidden><h1>Glossário</h1><p class="lead">{len(A)} termos. Nas páginas, eles aparecem sublinhados com pontinhos: clique em um deles para ir à página que explica. No computador, basta passar o mouse para ver a definição.</p><div class="glos">{h}</div></div></section>'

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

def inicio():
    legenda = "".join(f'<span class="k-{k}"><i></i>{t}</span>' for k, t in (("proc", "processa"), ("store", "guarda"), ("move", "movimenta"), ("gov", "governa"), ("bad", "problema"), ("n", "neutro")))
    lista = "".join(f'<div class="grupo"><h3>{g}</h3><div>' + "".join(f'<a href="#{i}" data-id="{i}">{ic(i)}<b><span class="num">{num[i]}</span> {curto[i]}</b>{OK}<small>{quando(i)}</small></a>' for i in l) + "</div></div>" for g, l in GRUPOS)
    return f'''<section id="p-hoje">
<h1 id="titulo">AWS Data Engineer</h1><p class="lead" id="sub">24 temas para a prova de 20 de março de 2027.</p>
<a class="feitobt cont" id="cont" href="#fundamentos">Começar pela página 1</a>
<div class="prox" id="prox"></div>
<div class="prog"><span id="quantos"></span><div id="prog" aria-hidden="true">{"".join(f'<i data-t="{i}"></i>' for i in ids)}</div><a href="#calendario">Ver calendário</a></div>
<div class="parte"><h2>O caminho do dado</h2><p>Quase toda questão da prova cabe em algum ponto deste desenho. Clique em uma caixa para abrir o tema.</p>{mapa()}
<div class="legenda">{legenda}</div></div>
<div class="parte"><h2>Os 24 temas</h2><p>Estude na ordem dos números. Cada tema tem quatro páginas: entender, detalhes, exemplos e revisar. A data é a do seu calendário.</p><div style="margin-top:20px">{lista}</div></div>
<div class="parte"><h2>Para usar junto</h2><div class="mais">{"".join(f'<a href="{u}"><b>{n}</b><p>{x}</p></a>' for u, n, x in EXTRAS["mais"])}</div></div>
</section>'''

def monta():
    f64 = lambda p: base64.b64encode((R / p).read_bytes()).decode()
    fonte = lambda n, p, w: f'@font-face{{font-family:"{n}";src:url(data:font/woff2;base64,{f64(p)}) format("woff2");font-weight:{w};font-display:swap}}'
    fontes = "\n".join([fonte("Instrument Sans", "app/fontes/instrument-sans.woff2", "400 700"), fonte("IBM Plex Mono", "app/fontes/plex-mono-400.woff2", "400"), fonte("IBM Plex Mono", "app/fontes/plex-mono-600.woff2", "600")])
    trocas = "\n".join(f"@container (max-width:{w}px){{.t{w}>.lado{{display:none}}.t{w}>.pe{{display:block}}}}" for w in range(400, 1001, 50))
    menu = f'<a href="#hoje" data-p="hoje">{D.icone("rel")}<span>Hoje</span></a><a href="#calendario" data-p="calendario">{D.icone("tab")}<span>Calendário</span></a><a href="#glossario" data-p="glossario">{D.icone("livro")}<span>Glossário</span></a>' + "".join(f"<h2>{g}</h2>" + "".join(f'<a href="#{i}" data-p="{i}" data-id="{i}"><i>{num[i]}</i><span>{curto[i]}</span>{OK}</a>' for i in l) for g, l in GRUPOS)
    cal = '<section id="p-calendario" hidden><h1>Calendário</h1><p class="lead">De 4 de janeiro a 20 de março de 2027. Os dias sublinhados abrem o tema.</p><div id="dias"></div></section>'
    temas = "\n".join(pagina(n, t) for n, t in enumerate(D.TEMAS)); A = alvos(); temas, ligados = liga(temas, A)
    gl = {t: [d, f"{tema}{f'-{k}' if k else ''}", f"{num[tema]}{f'.{k}' if k else ''} {curto[tema]}"] for t, (tema, k, d, _) in A.items()}
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")
    troca = {"fontes": fontes, "estilo": le("app/estilo.css").replace("/*TROCAS*/", trocas), "setas": D.SETAS, "ic_lupa": D.icone("lupa"), "menu": menu, "inicio": inicio(), "calendario": cal + glossario(A),
             "temas": temas, "cronograma": js(cron), "glossario": js(gl), "app": le("app/app.js")}
    s = re.sub(r"\{\{(\w+)\}\}", lambda m: troca[m[1]], le("app/modelo.html"))
    links = set(re.findall(r'href="#([\w-]+)"', s)); bons = set(ids) | {end(i, a)[1:] for i, a in PAGS} | {f"{i}-{k}" for i in ids for k, _, _ in SECOES[i]} | {"hoje", "calendario", "glossario"}
    assert links <= bons, links - bons
    SAIDA.parent.mkdir(exist_ok=True); SAIDA.write_text(s, "utf-8")
    print(f"{SAIDA.name}: {len(s) / 1024:.0f} KB, {len(ids)} temas, {sum(map(len, SECOES.values()))} seções, {ligados} termos ligados")
if __name__ == "__main__": monta()
