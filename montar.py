#!/usr/bin/env python3
"""Gera docs/index.html a partir de temas/, detalhes/, dados/ e app/.  Uso: python3 montar.py"""
import base64, html, importlib, json, pathlib, re, sys
from bs4 import BeautifulSoup
R = pathlib.Path(__file__).parent
sys.path.insert(0, str(R / "temas")); sys.path.insert(0, str(R))
import desenho as D
for m in ("a_guardar", "b_mover", "c_operar"): importlib.import_module(m)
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

def pagina(n, t):
    i = t["id"]; r = rev[i]; grupo = next(g for g, l in GRUPOS if i in l)
    blocos = "".join(f'<div class="bloco">{f"<h3>{D.rico(a)}</h3>" if a else ""}{f"<p>{D.rico(b)}</p>" if b else ""}{c}</div>' for a, b, c in t["blocos"])
    if i == "fundamentos": blocos += f'<div class="bloco"><h3>Quer praticar este tema?</h3><p>A <a href="{EXTRAS["aula"]}">aula interativa</a> cobre os mesmos assuntos em exercícios curtos, passo a passo.</p></div>'
    per = lambda tit, nota, itens: f'<div class="perg"><h3>{tit}</h3><button type="button">Mostrar todas</button></div><div class="rev">{f"<p class=nota>{nota}</p>" if nota else ""}{itens}</div>'
    prova = "".join(f"<details><summary><span>{s}</span></summary><div><b>{q}</b><p>{p}.</p></div></details>".replace("..</p>", ".</p>") for s, q, p in r["prova"])
    teste = "".join(f"<details><summary><span>{q}</span></summary><div>{a}</div></details>" for q, a in r["teste"])
    fontes = "".join(f'<li><a href="{html.escape(u)}">{n}</a></li>' for n, u in r["fontes"])
    abas = "".join(f'<a href="#{i}{"" if a == "entender" else "-" + a}" data-aba="{a}">{a.capitalize()}</a>' for a in ("entender", "detalhes", "revisar"))
    ant = f'<a href="#{ids[n - 1]}"><span>Anterior</span><b>{curto[ids[n - 1]]}</b></a>' if n else ""
    prx = f'<a href="#{ids[n + 1]}"{" class=so" if not n else ""}><span>Próximo</span><b>{curto[ids[n + 1]]}</b></a>' if n < 23 else ""
    return f'''<section id="p-{i}" data-tema="{i}" data-kw="{html.escape(t["kw"])}" hidden>
<header class="cab"><div><p class="onde">{grupo}, {r["dia"]}</p><h1>{r["titulo"]}</h1><p class="lead">{D.rico(t["lead"])}</p></div>
<button type="button" class="feitobt" aria-pressed="false">{OK.replace(" visto", "")}<span>Marcar como estudado</span></button></header>
<nav class="abas" aria-label="Partes do tema">{abas}</nav>
<div class="aba" data-aba="entender">{blocos}</div>
<div class="aba" data-aba="detalhes" hidden><div class="prosa corpo">{prosa(le(f"detalhes/{n + 1:02d}-{i}.html"))}</div></div>
<div class="aba" data-aba="revisar" hidden><div class="prosa corpo">{per("Como a prova descreve", "Leia a situação, responda de cabeça e só então abra.", prova)}{per("Teste rápido", "", teste)}<div class="perg"><h3>Fontes oficiais</h3></div><ul class="fontes">{fontes}</ul></div></div>
<nav class="vizinhos" aria-label="Outros temas">{ant}{prx}</nav>
</section>'''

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
    lista = "".join(f'<div class="grupo"><h3>{g}</h3><div>' + "".join(f'<a href="#{i}" data-id="{i}">{ic(i)}<b>{curto[i]}</b>{OK}<small>{quando(i)}</small></a>' for i in l) + "</div></div>" for g, l in GRUPOS)
    return f'''<section id="p-hoje">
<h1 id="titulo">AWS Data Engineer</h1><p class="lead" id="sub">24 temas para a prova de 20 de março de 2027.</p>
<div class="prox" id="prox"></div>
<div class="prog"><span id="quantos"></span><div id="prog" aria-hidden="true">{"".join(f'<i data-t="{i}"></i>' for i in ids)}</div><a href="#calendario">Ver calendário</a></div>
<div class="parte"><h2>O caminho do dado</h2><p>Quase toda questão da prova cabe em algum ponto deste desenho. Clique em uma caixa para abrir o tema.</p>{mapa()}
<div class="legenda">{legenda}</div></div>
<div class="parte"><h2>Os 24 temas</h2><p>Na ordem do cronograma. A data é o dia de estudar.</p><div style="margin-top:20px">{lista}</div></div>
<div class="parte"><h2>Para usar junto</h2><div class="mais">{"".join(f'<a href="{u}"><b>{n}</b><p>{x}</p></a>' for u, n, x in EXTRAS["mais"])}</div></div>
</section>'''

def monta():
    f64 = lambda p: base64.b64encode((R / p).read_bytes()).decode()
    fonte = lambda n, p, w: f'@font-face{{font-family:"{n}";src:url(data:font/woff2;base64,{f64(p)}) format("woff2");font-weight:{w};font-display:swap}}'
    fontes = "\n".join([fonte("Instrument Sans", "app/fontes/instrument-sans.woff2", "400 700"), fonte("IBM Plex Mono", "app/fontes/plex-mono-400.woff2", "400"), fonte("IBM Plex Mono", "app/fontes/plex-mono-600.woff2", "600")])
    trocas = "\n".join(f"@container (max-width:{w}px){{.t{w}>.lado{{display:none}}.t{w}>.pe{{display:block}}}}" for w in range(400, 1001, 50))
    menu = f'<a href="#hoje" data-p="hoje">{D.icone("rel")}<span>Hoje</span></a><a href="#calendario" data-p="calendario">{D.icone("tab")}<span>Calendário</span></a>' + "".join(f"<h2>{g}</h2>" + "".join(f'<a href="#{i}" data-p="{i}" data-id="{i}"><span>{curto[i]}</span>{OK}</a>' for i in l) for g, l in GRUPOS)
    cal = '<section id="p-calendario" hidden><h1>Calendário</h1><p class="lead">De 4 de janeiro a 20 de março de 2027. Os dias sublinhados abrem o tema.</p><div id="dias"></div></section>'
    troca = {"fontes": fontes, "estilo": le("app/estilo.css").replace("/*TROCAS*/", trocas), "setas": D.SETAS, "ic_lupa": D.icone("lupa"), "menu": menu, "inicio": inicio(), "calendario": cal,
             "temas": "\n".join(pagina(n, t) for n, t in enumerate(D.TEMAS)), "cronograma": json.dumps(cron, ensure_ascii=False).replace("<", "\\u003c"), "app": le("app/app.js")}
    s = re.sub(r"\{\{(\w+)\}\}", lambda m: troca[m[1]], le("app/modelo.html"))
    links = set(re.findall(r'href="#([\w-]+)"', s)); bons = set(ids) | {i + a for i in ids for a in ("-detalhes", "-revisar")} | {"hoje", "calendario"}
    assert links <= bons, links - bons
    SAIDA.parent.mkdir(exist_ok=True); SAIDA.write_text(s, "utf-8")
    print(f"{SAIDA.name}: {len(s) / 1024:.0f} KB, {len(ids)} temas, {s.count('<svg class=\"fluxo lado')} fluxos")
if __name__ == "__main__": monta()
