"""Kit de desenho do site: ícones, fluxos (SVG) e quadros (HTML).

Cores com significado fixo: azul processa, verde armazena, laranja movimenta, roxo governa,
cinza é neutro e vermelho é problema. As cores vêm do CSS, então o modo escuro sai de graça.
Cada fluxo sai em duas versões: deitado (computador) e em pé (celular).
"""
import html, os, re
from PIL import ImageFont
from lingua import t as _t, comentario, bloco, DIC
AQUI = os.path.dirname(os.path.abspath(__file__))
_f = {}
def larg(t, sz, b=False):
    k = (b, sz)
    if k not in _f: _f[k] = ImageFont.truetype(f"{AQUI}/app/fontes/medir-{'negrito' if b else 'regular'}.ttf", int(sz * 10))
    return _f[k].getlength(t) / 10
def quebra(t, sz, w, b=False):
    out = []
    for par in str(t).split("\n"):
        cur = ""
        for p in par.split(" "):
            n = (cur + " " + p).strip()
            if cur and larg(n, sz, b) > w: out.append(cur); cur = p
            else: cur = n
        out.append(cur)
    for l in out:
        if larg(l, sz, b) > w + 1: raise ValueError(f"não cabe: {l!r} {larg(l, sz, b):.0f} > {w:.0f}")
    return out
esc = html.escape
def encolhe(t, tamanhos, w, b=False):
    """Maior tamanho em que nenhuma palavra estoura a largura."""
    for sz in tamanhos:
        try: return sz, quebra(t, sz, w, b)
        except ValueError: pass
    raise ValueError(f"não cabe nem pequeno: {t!r} em {w:.0f}")
def rico(s):
    s = _t(s)
    s = re.sub(r"`([^`]+)`", lambda m: "<code>" + (esc(m[1]).replace(" ", "\u00a0") if len(m[1]) <= 24 else esc(m[1])) + "</code>", s)
    s = re.sub(r"\[([^\]]+)\]\(((?:#|https://)[^)\s]+)\)", lambda m: f'<a href="{esc(m[2])}">{m[1]}</a>', s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)

IC = {
 "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.400 3.600-7 8-7s8 2.600 8 7"/>',
 "app": '<rect x="3" y="4" width="18" height="16" rx="2.500"/><path d="M3 9h18M6.500 6.500h.01M9 6.500h.01"/>',
 "db": '<ellipse cx="12" cy="5.500" rx="8" ry="3"/><path d="M4 5.500v13c0 1.700 3.600 3 8 3s8-1.300 8-3v-13M4 12c0 1.700 3.600 3 8 3s8-1.300 8-3"/>',
 "balde": '<path d="M4 6.500 6 20h12l2-13.500"/><ellipse cx="12" cy="6" rx="8" ry="2.600"/>',
 "pasta": '<path d="M3 6.500A1.500 1.500 0 0 1 4.500 5H9l2 2.500h8.500A1.500 1.500 0 0 1 21 9v9.500a1.500 1.500 0 0 1-1.500 1.500h-15A1.500 1.500 0 0 1 3 18.500z"/>',
 "arq": '<path d="M6 3h8l4.500 4.500V21H6zM14 3v4.500h4.500"/>',
 "tab": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9.500h18M3 15h18M9.500 4v16"/>',
 "eng": '<circle cx="12" cy="12" r="3.200"/><path d="M12 3v3.500M12 17.500V21M3 12h3.500M17.500 12H21M5.600 5.600l2.500 2.500M15.900 15.900l2.500 2.500M5.600 18.400l2.500-2.500M15.900 8.100l2.500-2.500"/>',
 "raio": '<path d="M13 2.500 5 13.500h6.500L10.500 21.500 19 10.500h-6.500z"/>',
 "chave": '<circle cx="8" cy="15.500" r="4.200"/><path d="M11.200 12.300 20 3.500M16.200 7.300l3 3"/>',
 "cad": '<rect x="5" y="11" width="14" height="9.500" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
 "esc": '<path d="M12 3l7.500 3v5.500c0 4.500-3.200 7.800-7.500 9.500-4.300-1.700-7.500-5-7.500-9.500V6z"/><path d="m8.800 12 2.200 2.200 4.200-4.500"/>',
 "onda": '<path d="M3 6.500c3 0 3 2.500 6 2.500s3-2.500 6-2.500 3 2.500 6 2.500M3 12c3 0 3 2.500 6 2.500s3-2.500 6-2.500 3 2.500 6 2.500M3 17.500c3 0 3 2.500 6 2.500s3-2.500 6-2.500 3 2.500 6 2.500"/>',
 "fila": '<rect x="2.500" y="7" width="5" height="10" rx="1.200"/><rect x="9.500" y="7" width="5" height="10" rx="1.200"/><rect x="16.500" y="7" width="5" height="10" rx="1.200"/>',
 "sino": '<path d="M6 16.500V11a6 6 0 0 1 12 0v5.500l1.500 2h-15zM10 21.500h4"/>',
 "rel": '<circle cx="12" cy="12" r="8.500"/><path d="M12 7v5l3.500 2"/>',
 "lupa": '<circle cx="10.500" cy="10.500" r="6.500"/><path d="m15.500 15.500 5.500 5.500"/>',
 "graf": '<path d="M4 4v16h16M8.500 16v-4.500M12.500 16V7.500M16.500 16v-6"/>',
 "livro": '<path d="M5 19.500V5a2 2 0 0 1 2-2h12v18H6.500A1.500 1.500 0 0 1 5 19.500a1.500 1.500 0 0 1 1.500-1.500H19M9 7.500h6"/>',
 "srv": '<rect x="4" y="4" width="16" height="6.500" rx="1.600"/><rect x="4" y="13.500" width="16" height="6.500" rx="1.600"/><path d="M7.500 7.250h.01M7.500 16.750h.01M11 7.250h5M11 16.750h5"/>',
 "caixa": '<path d="m12 3 8 4.500v9L12 21l-8-4.500v-9zM4 7.500l8 4.500 8-4.500M12 12v9"/>',
 "cod": '<path d="m8.500 7-5 5 5 5M15.500 7l5 5-5 5"/>',
 "git": '<circle cx="6" cy="5.500" r="2.300"/><circle cx="6" cy="18.500" r="2.300"/><circle cx="18" cy="8.500" r="2.300"/><path d="M6 7.800v8.400M18 10.800c0 4.200-8.500 2.700-11.500 5.700"/>',
 "ok": '<circle cx="12" cy="12" r="8.500"/><path d="m8 12.300 2.700 2.700L16 9.500"/>',
 "nao": '<circle cx="12" cy="12" r="8.500"/><path d="m9 9 6 6M15 9l-6 6"/>',
 "alerta": '<path d="M12 3.500 21.500 20h-19zM12 10v4.500M12 17.200h.01"/>',
 "olho": '<path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12z"/><circle cx="12" cy="12" r="2.800"/>',
 "nuvem": '<path d="M7 18.500a4.500 4.500 0 0 1-.5-9 6 6 0 0 1 11.500 1.500 3.800 3.800 0 0 1-.5 7.500z"/>',
 "rede": '<circle cx="12" cy="5" r="2.300"/><circle cx="5" cy="19" r="2.300"/><circle cx="19" cy="19" r="2.300"/><path d="M12 7.300V12M12 12l-5.500 5M12 12l5.500 5"/>',
 "ia": '<path d="m11 3 1.900 5.600L18.500 10.500l-5.600 1.900L11 18l-1.900-5.600L3.500 10.500l5.600-1.900zM18.500 16l.9 2.100 2.100.9-2.100.9-.9 2.100-.9-2.100-2.100-.9 2.100-.9z"/>',
 "filtro": '<path d="M3.500 5h17L14 13v6l-4 2v-8z"/>',
 "carta": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.500 7 8.500 6.500L20.500 7"/>',
 "tag": '<path d="M3.500 11V4h7L21 14.500 14 21.500zM7.800 8.300h.01"/>',
 "globo": '<circle cx="12" cy="12" r="8.500"/><path d="M3.500 12h17M12 3.500c3.300 3 3.300 14 0 17M12 3.500c-3.300 3-3.300 14 0 17"/>',
 "troca": '<path d="M4 8h14l-3.500-3.500M20 16H6l3.500 3.500"/>',
 "hash": '<path d="M9 4 7 20M17 4l-2 16M4 9h16.500M3.500 15H20"/>',
 "loop": '<path d="M20 12a8 8 0 1 1-2.500-5.800M20 3.500v4.500h-4.500"/>',
}
def icone(n, cls=""): return f'<svg class="ic {cls}" viewBox="0 0 24 24" aria-hidden="true">{IC[n]}</svg>'

def _sinal(a, b): return 1 if b > a else -1 if b < a else 0
def _caminho(pts, r=12):
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        q = min(r, (abs(x1 - x0) + abs(y1 - y0)) / 2, (abs(x2 - x1) + abs(y2 - y1)) / 2)
        d += f" L{x1 - _sinal(x0, x1) * q:.1f} {y1 - _sinal(y0, y1) * q:.1f} Q{x1:.1f} {y1:.1f} {x1 + _sinal(x1, x2) * q:.1f} {y1 + _sinal(y1, y2) * q:.1f}"
    return d + f" L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"

def _um(nos, ligs, grupos, deitado, o):
    """Desenha uma orientação. Em pé, linha vira coluna e coluna vira linha."""
    G = bool(grupos); lin = [n[1] for n in nos.values()]; col = [n[0] for n in nos.values()]
    if deitado:
        nc = max(col) - min(col) + 1; nw = o.get("w") or (196 if nc <= 4 else 168); nh = o.get("h", 78)
        rot = [max(larg(q, 13) for q in l.split('\n')) for a, b, l, k in ligs if l and nos[a][0] != nos[b][0] and 'u' not in k]
        gx = o.get("gx") or max(60 if nc <= 4 else 44, (max(rot) + 26) if rot else 0); gy = o.get("gy") or (46 if G else 26)
        R = {k: (n[0] * (nw + gx), n[1] * (nh + gy), nw, nh) for k, n in nos.items()}
    else:
        k = max(lin) - min(lin) + 1; tot = 372
        viz = [l for a, b, l, q in ligs if nos[a][0] == nos[b][0]]; gx = max(18 if G else 12, 26 if viz and k > 2 else max([46] + [larg(l, 13) + 12 for l in viz]) if any(viz) else 34 if viz else 0)
        nw = min(o.get("wp", 172), (tot - (k - 1) * gx) / k); nh = o.get("hp", 112); lh = max([len(l.split("\n")) for a, b, l, q in ligs if l and nos[a][0] != nos[b][0]] or [0]); gy = o.get("gyp") or max(64 if G else 42, 16 * lh + 34)
        R = {i: (n[1] * (nw + gx), n[0] * (nh + gy), nw, nh) for i, n in nos.items()}
    s = []; X0 = Y0 = 1e9; X1 = Y1 = -1e9
    def lim(x, y, w, h):
        nonlocal X0, Y0, X1, Y1
        X0, Y0, X1, Y1 = min(X0, x), min(Y0, y), max(X1, x + w), max(Y1, y + h)
    etq = []; emg = {i for _, ids, _ in grupos for i in ids}
    for rot, ids, tipo in grupos:
        a = [R[i] for i in ids]; p, top = (14, 32) if deitado else (9, 40)
        x, y = min(r[0] for r in a) - p, min(r[1] for r in a) - top; w = max(r[0] + r[2] for r in a) + p - x; h = max(r[1] + r[3] for r in a) + p - y
        s.append(f'<rect class="gr k-{tipo}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="18"/>'); lim(x, y, w, h)
        lg = larg(rot, 13, True); gxr = x + 14 if deitado or w > lg + 60 else x + (w - lg) / 2
        etq.append(("" if deitado else f'<rect class="re k-{tipo}" x="{gxr - 5:.1f}" y="{y + 6:.1f}" width="{lg + 10:.1f}" height="19" rx="6"/>') + f'<text class="gt k-{tipo}" x="{gxr:.1f}" y="{y + 20:.1f}" font-size="13">{esc(rot)}</text>')
        if larg(rot, 13, True) > w - 20: raise ValueError(f"grupo estreito: {rot} ({'deitado' if deitado else 'em pé'})")
    rots = []
    for a, b, l, k in ligs:
        (ax, ay, aw, ah), (bx, by, bw, bh) = R[a], R[b]; am, bm = (ax + aw / 2, ay + ah / 2), (bx + bw / 2, by + bh / 2)
        volta = "u" in k
        if deitado: frente, atras = bx >= ax + aw, bx + bw <= ax
        else: frente, atras = by >= ay + ah, by + bh <= ay
        if volta:
            if deitado: yb = max(r[1] + r[3] for r in R.values()) + 26; P = [(am[0], ay + ah), (am[0], yb), (bm[0], yb), (bm[0], by + bh + 5)]
            else: xb = max(r[0] + r[2] for r in R.values()) + 16; P = [(ax + aw, am[1]), (xb, am[1]), (xb, bm[1]), (bx + bw + 5, bm[1])]
        elif frente or atras:
            z = 1 if frente else -1
            if deitado:
                p0, p1 = (ax + aw if frente else ax, am[1]), (bx - 5 if frente else bx + bw + 5, bm[1]); m = p1[0] - z * (gx / 2 - 3)
                P = [p0, p1] if abs(p0[1] - p1[1]) < 1 else [p0, (m, p0[1]), (m, p1[1]), p1]
            else:
                p0, p1 = (am[0], ay + ah if frente else ay), (bm[0], by - 5 if frente else by + bh + 5); m = by - 49 if frente and b in emg and a not in emg else p1[1] - z * (gy / 2 - 3)
                P = [p0, p1] if abs(p0[0] - p1[0]) < 1 else [p0, (p0[0], m), (p1[0], m), p1]
        else:
            if deitado: z = by > ay; P = [(am[0], ay + ah if z else ay), (bm[0], by - 5 if z else by + bh + 5)]
            else: z = bx > ax; P = [(ax + aw if z else ax, am[1]), (bx - 5 if z else bx + bw + 5, bm[1])]
        for x, y in P: lim(x - 2, y - 2, 4, 4)
        d = _caminho(P); cls = "lg" + (" tr" if "t" in k else "") + (" rz" if "r" in k else "")
        s.append(f'<path class="{cls}" d="{d}" marker-end="url(#ponta)"{" marker-start=\"url(#ponta-v)\"" if "2" in k else ""}/><path class="fx{" rz" if "r" in k else ""}" d="{d}"/>')
        if l:
            if len(P) == 2: x, y = (P[0][0] + P[1][0]) / 2, (P[0][1] + P[1][1]) / 2
            else: x, y = (P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2
            hor = abs(P[0][1] - P[-1][1]) < 1 if len(P) == 2 else False
            if hor and deitado: y -= 3 + 8 * len(l.split('\n'))
            lado = not deitado and abs(P[0][1] - P[-1][1]) < 1 and len(P) == 2
            if lado and larg(l, 13) > abs(P[0][0] - P[1][0]) + 5: continue
            if lado: y -= 3 + 8 * len(l.split('\n'))
            if volta and not deitado: x += max(larg(q, 13) for q in l.split('\n')) / 2 + 10
            rots.append((x, y, l, (hor and deitado) or (volta and not deitado) or lado, "r" in k))
    for i, n in nos.items():
        x, y, w, h = R[i]; _, _, ic, t, sub, tipo = n[:6]; href = n[6] if len(n) > 6 else None; lim(x - 1, y - 1, w + 2, h + 2)
        b = f'<rect class="no k-{tipo}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14"/>'
        if deitado:
            q = 38; tx = x + 12 + q + 11; W = w - 12 - q - 11 - 9
            b += f'<rect class="qd k-{tipo}" x="{x + 12:.1f}" y="{y + (h - q) / 2:.1f}" width="{q}" height="{q}" rx="10"/><svg class="ig k-{tipo}" x="{x + 12 + 8:.1f}" y="{y + (h - q) / 2 + 8:.1f}" width="22" height="22" viewBox="0 0 24 24">{IC[ic]}</svg>'
            (sa, A), (sb, B) = encolhe(t, (15.5, 14.5, 13.6), W, True), encolhe(sub, (13, 12.4), W) if sub else (13, []); H = len(A) * 18.5 + len(B) * 16 + (2 if B else 0); yy = y + (h - H) / 2
            if H > h - 5: raise ValueError(f"caixa baixa (deitado): {t!r} / {sub!r} {H:.0f} > {h - 5}")
            an, cx = "start", tx; la, lb = 18.5, 16
        else:
            q = 34; b += f'<rect class="qd k-{tipo}" x="{x + w / 2 - q / 2:.1f}" y="{y + 9:.1f}" width="{q}" height="{q}" rx="10"/><svg class="ig k-{tipo}" x="{x + w / 2 - 10:.1f}" y="{y + 16:.1f}" width="20" height="20" viewBox="0 0 24 24">{IC[ic]}</svg>'
            (sa, A), (sb, B) = encolhe(t, (14, 13, 12.2), w - 8, True), encolhe(sub, (12, 11.4), w - 8) if sub else (12, []); H = len(A) * 16.5 + len(B) * 14.5 + (2 if B else 0); yy = y + 47 + (h - 52 - H) / 2
            if H > h - 50: raise ValueError(f"caixa baixa (em pé): {t!r} / {sub!r} {H:.0f} > {h - 50}")
            an, cx = "middle", x + w / 2; la, lb = 16.5, 14.5
        for q_ in A: yy += la; b += f'<text class="nt" x="{cx:.1f}" y="{yy - la * .26:.1f}" font-size="{sa}" text-anchor="{an}">{esc(q_)}</text>'
        yy += 2 if B else 0
        for q_ in B: yy += lb; b += f'<text class="ns" x="{cx:.1f}" y="{yy - lb * .26:.1f}" font-size="{sb}" text-anchor="{an}">{esc(q_)}</text>'
        s.append(f'<a href="{href}" class="nl">{b}</a>' if href else b)
    s += etq
    for x, y, l, solto, ruim in rots:
        partes = l.split("\n"); w = max(larg(p, 13) for p in partes) + 12; h = 16 * len(partes) + 4
        s.append(("" if solto else f'<rect class="rb" x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="6"/>') + "".join(f'<text class="rt{" rz" if ruim else ""}" x="{x:.1f}" y="{y - h / 2 + 14.5 + j * 16:.1f}" font-size="13" text-anchor="middle">{esc(p)}</text>' for j, p in enumerate(partes))); lim(x - w / 2, y - h / 2, w, h)
    X0 -= 4; Y0 -= 4; X1 += 4; Y1 += 4; W = X1 - X0
    return f'<svg class="fluxo {"lado" if deitado else "pe"}" viewBox="{X0:.1f} {Y0:.1f} {W:.1f} {Y1 - Y0:.1f}" style="max-width:{W:.0f}px" role="img" aria-label="{esc(o.get("cap", "") or _t("Fluxo"))}">{"".join(s)}</svg>', W

def fluxo(nos, ligs, cap="", grupos=(), **o):
    """nos: {id: (coluna, linha, ícone, título, subtítulo, tipo[, link])}; ligs: ['a>b|rótulo|opções'].
    Opções: t tracejado, r vermelho, 2 dupla, u dá a volta."""
    L = []
    for x in ligs:
        p = (x + "||").split("|"); a, b = p[0].split(">"); L.append((a.strip(), b.strip(), _t(p[1].strip()), p[2]))
        assert a.strip() in nos and b.strip() in nos, x
    tr = lambda ns: {k: (*n[:3], _t(n[3]), n[4] and _t(n[4]), *n[5:]) for k, n in ns.items()}
    nos, grupos = tr(nos), [(_t(g), *r) for g, *r in grupos]
    if o.get("pe") and "nos" in o["pe"]: o["pe"] = {**o["pe"], "nos": tr(o["pe"]["nos"])}
    o["cap"] = _t(cap); a, wa = _um(nos, L, grupos, True, o); p = o.get("pe")
    b, _ = _um(p.get("nos", nos) if p else nos, L, grupos, False, {**o, **(p or {})})
    troca = min(900, max(400, round(wa * .80 / 50) * 50))  # abaixo desta largura, usa a versão em pé
    return figura(a + b, cap, f"t{troca}")

def figura(corpo, cap="", cls=""): return f'<figure class="fig {cls}">{corpo}{f"<figcaption>{rico(cap)}</figcaption>" if cap else ""}</figure>'
def quadros(itens, cols=3):
    return f'<div class="qs c{cols}">' + "".join(f'<div class="q">{f"<span class=\"qi k-{k}\">{icone(i)}</span>" if i else ""}<b>{rico(t)}</b><p>{rico(x)}</p></div>' for i, k, t, x in itens) + "</div>"
def barras(itens, cap="", maxv=None):
    m = maxv or max(v for _, v, _, _ in itens)
    return figura('<div class="bs">' + "".join(f'<div class="b"><span>{rico(r)}</span><i><u class="k-{k}" style="width:{max(v / m * 100, .6) if v else 0:.2f}%"></u></i><b>{_t(t)}</b></div>' for r, v, t, k in itens) + "</div>", cap)
def grade(cab, lin, cap="", mono=False, solto=False):
    """Tabela de demonstração. Prefixos: + destaque, ! lido/quente, ~ apagado, # escondido, - ruim."""
    M = {"+": "m", "!": "h", "~": "d", "#": "x", "-": "z"}
    def c(v, tg="td"):
        v = str(v); k = M.get(v[:1], "") if len(v) > 1 or v in "#" else ""
        return f'<{tg} class="{k}">{"&nbsp;" if k == "x" else rico(v[1:] if k else v)}</{tg}>'
    t = f'<div class="rola"><table class="gd{" mono" if mono else ""}">{"<thead><tr>" + "".join(c(x, "th") for x in cab) + "</tr></thead>" if cab else ""}<tbody>' + "".join("<tr>" + "".join(c(x) for x in l) + "</tr>" for l in lin) + "</tbody></table></div>"
    return t if solto else figura(t, cap)
def celulas(s):
    """'~parte_1 +dia' com cada célula traduzida; _ é o espaço dentro da célula."""
    if s in DIC or (r := _t(s)) != s: return _t(s)
    def uma(x):
        k = x[:1] if x[:1] in "+!~-=" and len(x) > 1 else ""; return k + _t(x[len(k):].replace("_", " ")).replace(" ", "_")
    return " ".join(uma(x) for x in s.split())
def fita(linhas, cap=""):
    """Fileiras de células. linhas: [(rótulo, 'a +b !c ~d', nota)]."""
    M = {"+": "m", "!": "h", "~": "d", "-": "z", "=": "g"}
    o = ""
    for r, cel, nota in linhas:
        o += f'<div class="fl"><span>{rico(r)}</span><div>' + "".join(f'<i class="{M.get(x[:1], "") if len(x) > 1 else ""}">{esc((x[1:] if x[:1] in M and len(x) > 1 else x).replace("_", " "))}</i>' for x in celulas(cel).split()) + f'</div>{f"<em>{rico(nota)}</em>" if nota else ""}</div>'
    return figura(f'<div class="ft">{o}</div>', cap)
def lados(*paineis, cap=""):
    """Painéis lado a lado: (título, tipo, html)."""
    return figura(f'<div class="ld n{len(paineis)}">' + "".join(f'<div class="p k-{k}"><h4>{rico(t)}</h4>{c}</div>' for t, k, c in paineis) + "</div>", cap)
def conta(passos, cap=""):
    return figura('<ol class="ct">' + "".join(f'<li{" class=\"fim\"" if i == len(passos) - 1 else ""}><span>{rico(a)}</span><code>{esc(_t(b))}</code><b>{rico(c)}</b></li>' for i, (a, b, c) in enumerate(passos)) + "</ol>", cap)
def linha(itens, cap=""):
    """Linha do tempo: (quando, título, texto, tipo)."""
    return figura('<ol class="tl">' + "".join(f'<li><i class="k-{k}"></i><span>{rico(q)}</span><b>{rico(t)}</b><p>{rico(x)}</p></li>' for q, t, x, k in itens) + "</ol>", cap)
def escolha(itens, cab=("Se você precisa de", "Use")):
    return '<div class="es"><div class="eh"><span>' + _t(cab[0]) + "</span><span>" + _t(cab[1]) + "</span></div>" + "".join(f'<div class="el"><span>{rico(a)}</span><b class="k-{k}">{rico(b)}</b></div>' for a, b, k in itens) + "</div>"
def texto(*ps): return "".join(f"<p>{rico(p)}</p>" for p in ps)
def codigo(lang, src, cap=""):
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.token import Token as K
    if lang == "text": src = comentario(src)
    C = {K.Comment: "c", K.Keyword: "k", K.Literal.String: "s", K.Name.Tag: "k"}; o = ""
    for t, v in lex(src.strip("\n"), get_lexer_by_name(lang)):
        if t in K.Comment: v = comentario(v)
        k = next((C[q] for q in C if t in q), None); o += f'<span class="{k}">{esc(v)}</span>' if k else esc(v)
    return figura(f"<pre>{o.rstrip()}</pre>", cap)
SETAS = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><marker id="ponta" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path class="pt" d="M2 1.500 7.500 5 2 8.500"/></marker>'
         '<marker id="ponta-v" viewBox="0 0 10 10" refX="3" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path class="pt" d="M8 1.500 2.500 5 8 8.500"/></marker></defs></svg>')
TEMAS = []
def tema(id, curto, lead, *blocos, kw=""):
    """blocos: (título, texto, desenho). O primeiro é o desenho principal, sem título."""
    TEMAS.append(dict(id=id, curto=curto, lead=lead, blocos=blocos, kw=kw))
def ft(linhas): return fita(linhas).replace('<figure class="fig "><div class="ft">', '<div class="ft">').replace("</div></figure>", "</div>")
def seg(itens, cap=""):
    """Barra única dividida em partes: (valor, rótulo, tipo)."""
    t = sum(v for v, _, _ in itens)
    return figura('<div class="sg">' + "".join(f'<div class="k-{k}" style="flex:{v}"><b>{v}</b><span>{rico(r)}</span></div>' for v, r, k in itens) + "</div>", cap)
def colunas(vals, k="proc", rot=None, topo=lambda v: v):
    m = max(max(v) if isinstance(v, (list, tuple)) else v for v in vals); m = rot or m
    return '<div class="cl">' + "".join(f'<div><b>{topo(v) if i == 0 else ""}</b><i class="k-{k}" style="height:{max(2, v / m * 130):.0f}px"></i><span>{i + 1}</span></div>' for i, v in enumerate(vals)) + "</div>"
def svg(w, h, corpo, cap=""): return f'<svg class="solto" viewBox="0 0 {w} {h}" style="max-width:{int(w * 1.22)}px" role="img" aria-label="{esc(_t(cap))}">{corpo}</svg>'
def tx(x, y, s, sz=14, a="start", c="nt"): return f'<text x="{x}" y="{y}" font-size="{sz}" text-anchor="{a}" class="{c}">{esc(_t(s))}</text>'

# ---------- aba Exemplos, aprofundamento e glossário ----------
EXEMPLOS, MAIS = {}, {}
def ex(id, *blocos):
    """Aba Exemplos. Cada bloco: (título, parte, parte...); parte é texto ou desenho pronto (começa com <)."""
    assert id not in EXEMPLOS, id; EXEMPLOS[id] = blocos
def mais(id, *blocos):
    """Seções a mais no fim da aba Detalhes, no mesmo formato."""
    assert id not in MAIS, id; MAIS[id] = blocos
def partes(ps): return "".join(p if p.startswith("<") else f"<p>{rico(p)}</p>" for p in ps)
def _pinta(lang, src):
    h = codigo(lang, src); return h[h.index("<pre>"):h.index("</pre>") + 6]
def cod(arq, trecho):
    """Trecho de um arquivo de laboratorio/, entre '#@ nome' e '#@'. O que aparece no site é o que roda."""
    ls = open(f"{AQUI}/laboratorio/{arq}", encoding="utf-8").read().split("\n"); i = next(n for n, l in enumerate(ls) if l.strip() == f"#@ {trecho}")
    j = next(n for n, l in enumerate(ls) if n > i and l.strip() == "#@"); ls = ls[i + 1:j]; rec = min(len(l) - len(l.lstrip()) for l in ls if l.strip())
    txt = "\n".join(l[rec:] for l in ls); so_sql = re.fullmatch(r'\w+ = """\n(.*)"""', txt, re.S)
    return (_pinta("sql", so_sql[1]) if so_sql else _pinta("yaml" if arq.endswith("yaml") else "python", txt)) + f'<p class="arq">laboratorio/{arq}</p>'
def saida(arq, parte):
    """Resultado real daquela parte, gravado por laboratorio/rodar_tudo.py."""
    t = open(f"{AQUI}/laboratorio/saidas/{arq}.txt", encoding="utf-8").read().split("@@ ")
    return f'<pre class="res">{esc(bloco(next(x for x in t if x.split(chr(10))[0] == parte).split(chr(10), 1)[1].rstrip()))}</pre>'
def src(lang, texto): return _pinta(lang, texto)
def fonte(nome, url): return f'<p class="fonte">{_t("Fonte:")} <a href="{esc(url)}">{esc(_t(nome))}</a></p>'
def tabela(cab, lin): return "<table><thead><tr>" + "".join(f"<th>{rico(c)}</th>" for c in cab) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f'<td data-l="{esc(re.sub("[`*]", "", _t(h)))}">{rico(c)}</td>' for h, c in zip(cab, l)) + "</tr>" for l in lin) + "</tbody></table>"
def lista(*its): return "<ul>" + "".join(f"<li>{rico(i)}</li>" for i in its) + "</ul>"
def passos(*its): return "<ol>" + "".join(f"<li>{rico(i)}</li>" for i in its) + "</ol>"
