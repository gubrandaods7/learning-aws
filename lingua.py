"""Versão em inglês. O texto é escrito em português; t() troca cada frase pela tradução.

As traduções ficam em traducao/en.json, na forma {"frase em português": "frase em inglês"}.
montar.py roda duas vezes, uma por língua, e junta as duas em docs/index.html. Frase nova ou
alterada em português fica sem par: o site mostra o português no lugar, e montar.py avisa.
  python3 lingua.py            lista em traducao/falta.txt as frases sem tradução, numeradas
  python3 lingua.py ARQUIVO    lê "número|tradução" (ou "número|=" para deixar igual) e grava
"""
import json, os, pathlib, re
PASTA = pathlib.Path(__file__).parent / "traducao"
LINGUA = os.environ.get("LINGUA", "pt")
_f = PASTA / "en.json"
DIC = json.loads(_f.read_text("utf-8")) if _f.exists() else {}
PRONTAS = set(DIC.values())
FALTA = {}                                               # frase: None, na ordem em que apareceu
def neutra(s):
    """Não há o que traduzir: número, código, sigla."""
    s = re.sub(r"`[^`]*`|<code>.*?</code>|<[^>]+>|https?://\S+", " ", s)
    return not re.search(r"[A-Za-zÀ-ú][a-zà-ú]|(?<!\S)(?:[aeo]|ou)(?!\S)", re.sub(r"\w+(?:[_.=/]+\w+)+", " ", s))
_num = re.compile(r"(?<![\w.,])(?!0\d*\.)(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d+)(?![\w]|[.,]\d|-\d)")
_mes = re.compile(r"(\d+)(?: e (\d+))?/(jan|fev|mar)\b")
_feitos = set()                                          # já no formato inglês: não trocar de volta
def numeros(s):
    """'1.024,5 MB' vira '1,024.5 MB', e '10h05' vira '10:05'."""
    if s in _feitos: return s
    s = re.sub(r"\b(\d{1,2})h([0-5]\d)\b", r"\1:\2", s)
    s = _num.sub(lambda m: m[0].translate({44: 46, 46: 44}), s); _feitos.add(s); return s
def datas(s):
    """'6 e 7/jan' vira 'Jan 6 and 7'."""
    return _mes.sub(lambda m: {"jan": "Jan", "fev": "Feb", "mar": "Mar"}[m[3]] + " " + m[1] + (f" and {m[2]}" if m[2] else ""), s).replace(" e ", " and ")
def t(s):
    if not isinstance(s, str) or LINGUA == "pt": return s
    if s in DIC: return DIC[s]
    c = s.strip()
    if c in DIC: return s.replace(c, DIC[c])
    if not c or c in PRONTAS: return s
    if re.fullmatch(rf"{_mes.pattern}(?: e {_mes.pattern})?", c): return datas(s)
    if neutra(c): return numeros(s)
    FALTA[c] = None
    return s
def comentario(v):
    """Só o texto do comentário de código: '-- por último' vira '-- last'."""
    if LINGUA == "pt": return v
    return "\n".join(re.sub(r"^(\s*(?:#|--|//|/\*)\s*)(.*?)(\s*)$", lambda m: m[1] + t(m[2]) + m[3], l) for l in v.split("\n"))
def bloco(txt):
    """Resultado de programa: traduz cada trecho separado por espaços, sem desalinhar as colunas."""
    if LINGUA == "pt": return txt
    def linha(l):
        o, deve = "", 0
        for p in re.split(r"( {2,})", l):
            if p.startswith("  "): n = max(1, len(p) - deve); deve -= len(p) - n; o += " " * n
            else: q = t(p); deve += len(q) - len(p); o += q
        return o
    return "\n".join(linha(l) for l in txt.split("\n"))

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        lista = [l for l in (PASTA / "falta.txt").read_text("utf-8").split("\n") if l]
        frase = {n: s for n, s in (l.split("|", 1) for l in lista)}; novas, erros = {}, []
        for l in pathlib.Path(sys.argv[1]).read_text("utf-8").split("\n"):
            if not l.strip(): continue
            n, en = l.split("|", 1); pt = frase[n]; en = pt if en == "=" else en
            conf = lambda s: (s.count("`"), s.count("**"), sorted(re.findall(r"\]\((\S+?)\)", s)), sorted(re.findall(r"<[^>]+>", s)), s.count("{}"))
            if conf(pt) != conf(en): erros.append(f"{n}: {pt[:90]}\n     {en[:90]}\n     {conf(pt)} {conf(en)}")
            novas[pt.replace("⏎", "\n")] = en.replace("⏎", "\n")
        print("\n".join(erros)); DIC.update(novas)
        _f.write_text(json.dumps(DIC, ensure_ascii=False, indent=0), "utf-8"); print(f"{len(novas)} gravadas, {len(erros)} para conferir, {len(DIC)} no total")
    else:
        import subprocess
        subprocess.run([sys.executable, str(PASTA.parent / "montar.py")], check=True)
