/* As duas línguas estão na página: a que aparece fica em <main>, a outra em <template>. Trocar guarda uma,
   põe a outra e chama app() de novo. O progresso (est) é um só. */
const PROGRESSO = {}, PARTES = {}, CHL = "aws-visual-lingua";
function app(LING, sinal) {
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const temas = $$("main > section[data-tema]"), ids = temas.map(t => t.dataset.tema);
const dado = n => JSON.parse($(`#${n}-${LING}`).textContent), ING = LING === "en";
const TEXTOS = dado("textos"), T = (s, ...v) => (TEXTOS[s] || s).replace(/\{(\d)\}/g, (_, k) => v[k]);
const ouve = (alvo, ev, f, o) => alvo.addEventListener(ev, f, { ...o, signal: sinal });
const termos = dado("termos");
const nome = id => $(`#menu a[data-id="${id}"] span`).textContent;
const soltas = $$("main > section:not([data-tema])").map(s => s.id.slice(2)), labs = soltas.filter(s => /^lab-\d$/.test(s));
const esc = s => String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const etapas = dado("passos").map(([nome, l]) => [nome, l.map(([id, titulo, horas, tipo, tem, aula]) => ({ id, titulo, horas, tipo, tem, aula }))]), passos = etapas.flatMap(e => e[1]);

/* ---------- datas (sempre no horário local) ---------- */
const MES = ING ? ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] : ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const data = s => { const [a, m, d] = s.split("-").map(Number); return new Date(a, m - 1, d); };
const texto = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const diames = d => ING ? `${MES[d.getMonth()]} ${d.getDate()}` : `${d.getDate()}/${MES[d.getMonth()]}`;
const tempo = h => h ? `${Math.floor(h) ? Math.floor(h) + "h" : ""}${h % 1 ? Math.round(h % 1 * 60) + (Math.floor(h) ? "" : " min") : ""}` : T("livre");
const faltam = (a, b) => Math.round((data(b) - data(a)) / 864e5);

/* ---------- temas estudados ----------
   Fica no navegador. Quando a página abre pelo Claude, também sincroniza entre aparelhos. */
const CH = "aws-visual-v1";
const est = PROGRESSO; let col = null;
try { Object.assign(est, JSON.parse(localStorage.getItem(CH))); } catch { }
const guarda = () => { try { localStorage.setItem(CH, JSON.stringify(est)); } catch { } };
const feito = id => !!est[id]?.feito;
const voando = new Set(), PAG = "_pagina";
async function envia(id) {
  if (!col || voando.has(id)) return;
  voando.add(id);
  const e = est[id];
  let foi = false;
  const { pend, ...limpo } = e;
  try { await col.doc(id).set(limpo); foi = true; } catch { }
  voando.delete(id);
  if (!foi) { setTimeout(() => est[id]?.pend && envia(id), 15000); return; }
  if (est[id].em === e.em) { delete est[id].pend; guarda(); salvo(); }
  else if (est[id].pend) envia(id); // mudou enquanto gravava
}
function marca(id) {
  const muda = [id], em = new Date().toISOString();
  /* tema estudado: as aulas dele também estão feitas. O contrário não vale, porque a aula é só uma parte do tema */
  if (ids.includes(id) && !feito(id)) for (const x of passos) if (x.aula && !feito(x.id) && x.tem.includes(id) && x.tem.every(t => t === id || feito(t))) muda.push(x.id);
  for (const x of muda) est[x] = { feito: !feito(x), em, pend: 1 };
  guarda(); pinta(); muda.forEach(envia);
}
function pinta() {
  let n = 0;
  for (const id of ids) {
    const f = feito(id); n += f;
    $$(`[data-id="${id}"]`).forEach(a => a.classList.toggle("feito", f));
    for (const b of $$(`#p-${id} :is(.cab,.fim) .feitobt`)) { b.setAttribute("aria-pressed", f); $("span", b).textContent = f ? T("Estudado") : T("Marcar como estudado"); }
    $(`#prog i[data-t="${id}"]`).className = f ? "sim" : "";
  }
  for (const id of labs) {
    const f = feito(id);
    $$(`[data-id="${id}"]`).forEach(a => a.classList.toggle("feito", f));
    for (const b of $$(`#p-${id} :is(.cab,.fim) .feitobt`)) { b.setAttribute("aria-pressed", f); $("span", b).textContent = f ? T("Feito") : T("Marcar como feito"); }
  }
  pronto(); pintaPassos();
  const c = $("#cont"), p = est[PAG]?.pag, a = p && $(`.abas a[href="#${CSS.escape(p)}"]`);
  c.href = "#" + (a ? p : ids[0]);
  c.textContent = a ? T("Continuar em {0}. {1}: {2}", ids.indexOf(a.closest("section").dataset.tema) + 1, nome(a.closest("section").dataset.tema), a.textContent) : T("Começar pela página 1");
  $("#quantos").textContent = n === ids.length ? T("Os 24 temas estudados") : T("{0} de {1} temas estudados", n, ids.length);
}
(async () => {
  try {
    const [db, user] = await Promise.all([window.claude?.use?.("db"), window.claude?.use?.("user")]);
    const eu = db && user && await user.id();
    if (!eu || sinal.aborted) return;
    col = db.collection("data/users/" + eu); salvo();
    const para = col.onSnapshot(s => {
      if (sinal.aborted) return;
      for (const d of s.docs) {
        const v = d.data();
        if (est[d.id] && est[d.id].em >= v.em) continue;
        if (ids.includes(d.id) || labs.includes(d.id) || passos.some(x => x.id === d.id)) est[d.id] = { feito: !!v.feito, em: String(v.em) };
        else if (/^_(guia|sim[123]|and[123])$/.test(d.id)) est[d.id] = JSON.parse(JSON.stringify(v));
        else if (d.id === "_prova") est._prova = { dia: String(v.dia).match(/^\d{4}-\d\d-\d\d$/)?.[0] || "", em: String(v.em) };
        if (d.id === PAG) est[PAG] = { pag: String(v.pag), em: String(v.em) };
      }
      guarda(); pinta();
      /* chegou progresso de outro aparelho, e aqui ainda não começou nada: mostra o que veio */
      if (!$("#p-simulados").hidden && !$("#p-simulados .qt")) cartoes();
      if (!$("#p-simulado").hidden && !$("#p-simulado .qt")) simulado(simAtual);
      if (!s.metadata?.fromCache) { chegou = true; salvo(); }
      if (!s.metadata?.fromCache) for (const id in est) if (est[id].pend) envia(id);
    }, () => { });
    if (typeof para === "function") sinal.addEventListener("abort", para);
  } catch { }
})();

/* ---------- início e passos ---------- */
const VISTO = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.500 4.500 4.500L19 7.500"/></svg>';
const bola = (x, t = "") => `<button type="button" class="bola" data-passo="${x.id}" aria-pressed="${feito(x.id)}" aria-label="${T("Feito")}: ${esc(x.titulo)}">${VISTO}${t}</button>`;
const tit = x => x.tem[0] ? `<a href="#${x.tem[0]}">${esc(x.titulo)}</a>` : `<b>${esc(x.titulo)}</b>`;
let chegou = false;
function salvo() {
  const falta = Object.values(est).some(e => e?.pend);
  $("#salvo").textContent = !col ? T("Progresso salvo neste navegador") : falta || !chegou ? T("Sincronizando…") : T("Progresso salvo na sua conta, em todos os aparelhos");
}
function pintaPassos() {
  if (!$("#lista").children.length) $("#lista").innerHTML = etapas.map(([n, l]) => `<div class="sem"><h2>${esc(n)} <span></span></h2>${l.map(x => `<div data-linha="${x.id}">${bola(x)}${tit(x)}<span>${esc(x.tipo)}</span><span>${tempo(x.horas)}</span></div>`).join("")}</div>`).join("");
  $$("#lista .sem").forEach((s, k) => { const l = etapas[k][1]; $("h2 span", s).textContent = T("{0} de {1}", l.filter(x => feito(x.id)).length, l.length); });
  const falta = passos.filter(x => !feito(x.id)), n = passos.length - falta.length;
  $$("[data-linha]").forEach(d => { const f = feito(d.dataset.linha); d.className = f ? "foi" : d.dataset.linha === falta[0]?.id ? "agora" : ""; $("button", d).setAttribute("aria-pressed", f); });
  const prox = $("#prox"), foco = prox.contains(document.activeElement);
  prox.innerHTML = falta.slice(0, 4).map((x, k) => `<div class="${k ? "" : "agora"}"><span>${esc(x.tipo)} · ${tempo(x.horas)}</span>${tit(x)}${bola(x, T("Marcar como feito"))}</div>`).join("");
  if (foco) $("button", prox)?.focus();
  $("#qvem").hidden = !falta.length; $("#qvem").textContent = T("Próximos passos");
  $("#titulo").textContent = !n ? T("Comece pelo primeiro passo") : falta.length ? T("{0} de {1} passos feitos", n, passos.length) : T("Todos os passos feitos");
  inicio(); salvo();
}
/* a contagem só aparece quando a data da prova foi preenchida */
function inicio() {
  const dia = est._prova?.dia, q = dia ? faltam(texto(new Date()), dia) : null, c = $("#prova");
  if (c !== document.activeElement) c.value = dia || "";
  $("#sub").textContent = q === null || q < 0 ? T("Vá na ordem, no seu tempo. Marque o que terminar e continue daqui em qualquer dia.") : q === 0 ? T("Hoje é a prova. Leia o pedido no fim de cada questão antes das alternativas.") : q === 1 ? T("A prova é amanhã.") : T("Faltam {0} dias para a prova, em {1}.", q, diames(data(dia)));
}
for (const s of ["#prox", "#lista"]) ouve($(s), "click", e => { const b = e.target.closest("[data-passo]"); if (b) marca(b.dataset.passo); });
ouve($("#prova"), "change", e => { est._prova = { dia: e.target.value, em: new Date().toISOString(), pend: 1 }; guarda(); inicio(); salvo(); envia("_prova"); });

/* ---------- navegação ---------- */
const ABAS = ["detalhes", "exemplos", "revisar"], NOMEABA = { detalhes: T("detalhes"), exemplos: T("exemplos"), revisar: T("revisar") };
function onde() {
  const h = location.hash.slice(1);
  if (ids.includes(h)) return [h, "entender"];
  const m = h.match(/^(.+)-([a-z]+|\d+)$/);
  if (m && ids.includes(m[1])) {
    if (ABAS.includes(m[2])) return [m[1], m[2]];
    const s = document.getElementById(`s-${h}`);             // #dynamodb-3 é a seção 4.3
    if (s) return [m[1], s.closest(".aba").dataset.aba, s];
  }
  if (/^simulado-[123]$/.test(h)) return ["simulado", ""];
  if (soltas.includes(h) && h !== "simulado") return [h, ""];
  if (m && soltas.includes(m[1]) && document.getElementById(`s-${h}`)) return [m[1], "", document.getElementById(`s-${h}`)];
  return ["hoje", ""];
}
let atual = "";
function mostra() {
  const [p, aba, sec] = onde(), k = p === "simulado" ? location.hash : p + aba;
  $$("main > section").forEach(s => s.hidden = s.id !== "p-" + p);
  if (aba) {
    $$(`#p-${p} .aba`).forEach(a => a.hidden = a.dataset.aba !== aba);
    $$(`#p-${p} .abas a`).forEach(a => a.dataset.aba === aba ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  }
  const mp = labs.includes(p) ? "laboratorios" : p === "simulado" ? "simulados" : p;
  $$("#menu a").forEach(a => a.dataset.p === mp ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $(`#menu a[aria-current]`)?.scrollIntoView({ block: "nearest" });
  if (p === "simulados") cartoes();
  if (p === "simulado") simulado(+location.hash.slice(-1));
  const tp = aba ? nome(p) : $(`#p-${p}`).dataset.nome;
  document.title = (tp ? tp + " · " : "") + T("AWS Data Engineer visual");
  fecha(); inicio();
  some();
  if (aba) lembra(p + (aba === "entender" ? "" : "-" + aba));
  if (sec) { atual = k; sec.scrollIntoView(); sec.classList.remove("achei"); void sec.offsetWidth; sec.classList.add("achei"); return; }
  if (k !== atual) {
    const troca = atual && aba && atual.startsWith(p) && ids.includes(p), ab = aba && $(`#p-${p} .abas`);
    if (troca && ab.getBoundingClientRect().top < 0) ab.scrollIntoView(); else if (!troca) scrollTo(0, 0);
    atual = k;
  }
}
let espera = 0;
function lembra(pag) {
  if (est[PAG]?.pag === pag) return;
  est[PAG] = { pag, em: new Date().toISOString(), pend: 1 }; guarda(); pinta();
  clearTimeout(espera); espera = setTimeout(() => envia(PAG), 4000);
}
const abre = () => { document.body.classList.add("aberto"); $("#abremenu").setAttribute("aria-expanded", "true"); };
const fecha = () => { document.body.classList.remove("aberto"); $("#abremenu").setAttribute("aria-expanded", "false"); };
$("#abremenu").onclick = abre; $("#veu").onclick = fecha;
$("#abrebusca").onclick = () => { abre(); setTimeout(() => $("#busca").focus(), 60); };

/* ---------- busca ---------- */
const limpa = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
let indice = null;
/* texto de um trecho, com espaço entre células e sem o desenho repetido do celular */
const sem = h => { const c = h.cloneNode(true); $(".num", c)?.remove(); return c.textContent.trim(); };
function lido(e) {
  const c = e.cloneNode(true);
  $$("svg.pe,h3", c).forEach(z => z.remove());
  $$("text,td,th,p,li,b,span,i,div", c).forEach(z => z.append(" "));
  return c.textContent;
}
function indexa() {
  indice = [];
  for (const [t, [d, h, o]] of Object.entries(termos)) indice.push({ id: h, aba: "", n: T("Glossário"), t, x: d, p: 34, el: null, gl: o });
  for (const t of temas) {
    const id = t.dataset.tema, n = nome(id);
    indice.push({ id, aba: "", n, t: n, x: $(".lead", t).textContent, kw: t.dataset.kw, p: 30, el: null });
    for (const a of $$(".aba", t)) {
      const s = a.dataset.aba === "entender" ? "" : "-" + a.dataset.aba;
      let it = null;
      const el = a.dataset.aba === "entender" ? $$(".bloco", a) : [...$(".corpo", a).children];
      for (const e of el) {
        if (e.matches(".gp")) continue;
        const tit = e.matches(".bloco") ? $("h3", e) : e.matches("h3") ? e : null;
        if (e.matches(".qz")) continue;
        if (a.dataset.aba === "revisar") {
          for (const d of $$("details", e)) indice.push({ id, aba: s, n, t: $("summary", d).textContent, x: lido(d.lastElementChild), p: 0, el: d });
          continue;
        }
        if (tit || !it) { it = { id: tit ? tit.id.slice(2) : id, aba: tit ? "" : s, n: n + (s ? ", " + NOMEABA[a.dataset.aba] : ""), t: tit ? sem(tit) : n, x: "", p: s ? 4 : 6, el: null }; indice.push(it); }
        if (e !== tit) it.x += " " + lido(e);
      }
    }
  }
  for (const s of $$(".avulsa")) {
    const id = s.id.slice(2), n = s.dataset.nome, c = $(".corpo", s);
    if (id === "simulado") continue;
    let it = { id, aba: "", n, t: n, x: $(".lead", s)?.textContent || "", p: 12, el: null }; indice.push(it);
    if (!c || id === "mapa") continue;
    for (const e of c.children) {
      if (e.matches("h3")) { it = { id: e.id.slice(2), aba: "", n, t: e.textContent, x: "", p: id === "decisoes" ? 7 : 3, el: null }; indice.push(it); }
      else if (!e.matches(".gp,.fim,.pager")) it.x += " " + lido(e);
    }
  }
  for (const i of indice) { i.x = i.x.replace(/\s+/g, " ").trim(); i.lt = limpa(i.t); i.lx = limpa(i.x); i.lk = limpa(i.kw || ""); }
}
function trecho(i, ts) {
  const k = Math.min(...ts.map(t => i.lx.indexOf(t)).filter(p => p >= 0));
  if (!isFinite(k)) return i.kw ? esc(i.x.slice(0, 92)) + " …" : "";
  const a = Math.max(0, i.x.lastIndexOf(" ", Math.max(0, k - 24)) + 1), s = i.x.slice(a, a + 92);
  return esc((a ? "… " : "") + s + (a + 92 < i.x.length ? " …" : ""));
}
let achou = [];
function busca() {
  const q = limpa($("#busca").value.trim()), r = $("#achados");
  $("#menu").hidden = !!q; r.hidden = !q;
  if (!q) return;
  if (!indice) indexa();
  const ts = q.split(/\s+/);
  /* "4" abre o tema 4 e "4.6" abre a seção 4.6 */
  const num = q.match(/^(\d{1,2})(?:\.(\d{0,2}))?$/), tema = num && temas[num[1] - 1]?.dataset.tema;
  const direto = !tema ? [] : indice.filter(i => !i.gl && (num[2] ? i.id === tema + "-" + num[2] : i.kw && i.id === tema));
  achou = [...direto, ...indice.filter(i => !direto.includes(i)).map(i => {
    let p = i.p;
    for (const t of ts) {
      const a = i.lt.indexOf(t), b = i.lx.indexOf(t);
      if (a < 0 && b < 0) { if (!i.lk.includes(t)) return null; p += 6; continue; }
      p += a === 0 ? 40 : a > 0 ? 25 : new RegExp("\\b" + t.replace(/[^a-z0-9]/g, "\\$&")).test(i.lx) ? 8 : 1;
    }
    return { i, p };
  }).filter(Boolean).sort((a, b) => b.p - a.p).map(a => a.i)].slice(0, 14);
  r.innerHTML = achou.length ? achou.map((i, k) => `<a href="#${i.id}${i.aba}" data-k="${k}"><b>${esc(i.t.length > 90 ? i.t.slice(0, 88) + "…" : i.t)}</b><small>${i.gl ? esc(i.x) + " " + T("Em {0}.", esc(i.gl)) : (i.t === i.n ? "" : esc(i.n) + (i.aba ? ", " + NOMEABA[i.aba.slice(1)] : "") + (trecho(i, ts) ? ": " : "")) + trecho(i, ts)}</small></a>`).join("") : `<p>${T("Nada encontrado. Tente o nome do serviço ou uma palavra mais curta.")}</p>`;
}
$("#busca").oninput = busca;
$("#busca").onkeydown = e => { if (e.key === "Enter") $("#achados a")?.click(); if (e.key === "Escape") { e.target.value = ""; busca(); e.target.blur(); } };
$("#achados").onclick = e => {
  const a = e.target.closest("a"); if (!a) return;
  const i = achou[a.dataset.k];
  if (i.el?.matches("details")) i.el.open = true;
  setTimeout(() => i.el && !i.el.matches(".bloco:first-child") && i.el.scrollIntoView({ block: "start" }), 40);
  fecha();
};
ouve(window, "keydown", e => {
  if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); abre(); $("#busca").focus(); }
  if (e.key === "Escape") { fecha(); some(); }
  if ((e.key === "ArrowRight" || e.key === "ArrowLeft") && !e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey && !document.activeElement.closest("input,pre,.rola"))
    $(`main > section:not([hidden]) .pager a.${e.key === "ArrowRight" ? "prx" : "ant"}`, $("main > section:not([hidden]) .aba:not([hidden])") || document)?.click();
});

/* ---------- definição ao passar o mouse em um termo ---------- */
const pop = $("#pop"); let quer = 0;
function some() { clearTimeout(quer); pop.hidden = true; }
function aparece(a) {
  const [d, , o] = termos[a.dataset.g], r = a.getClientRects()[0];
  pop.replaceChildren(); const b = document.createElement("b"), s = document.createElement("span");
  b.textContent = a.dataset.g; s.textContent = T("Explicado em {0}", o); pop.append(b, d, s);
  pop.hidden = false;
  const w = pop.offsetWidth, h = pop.offsetHeight;
  const ini = Math.max(12, $("main").getBoundingClientRect().left + 12);
  pop.style.left = Math.max(ini, Math.min(innerWidth - w - 12, r.left + r.width / 2 - w / 2)) + "px";
  pop.style.top = (r.top - h - 10 > 8 ? r.top - h - 10 : r.bottom + 10) + "px";
}
if (matchMedia("(hover:hover)").matches) {
  ouve(document, "mouseover", e => { const a = e.target.closest?.("a.t"); some(); if (a) quer = setTimeout(aparece, 160, a); });
  ouve(window, "scroll", some, { passive: true });
}
ouve(document, "focusin", e => { const a = e.target.closest?.("a.t"); a && a.matches(":focus-visible") ? aparece(a) : some(); });

/* ---------- botões ---------- */
$$("section[data-tema] .cab .feitobt, section[data-lab] .cab .feitobt, .fim .feitobt").forEach(b => b.onclick = () => { const { tema, lab } = b.closest("section").dataset; marca(tema || lab); });
$$(".perg button").forEach(b => b.onclick = () => {
  const d = $$("details", b.closest(".perg").nextElementSibling), ab = d.some(x => !x.open);
  d.forEach(x => x.open = ab); b.textContent = ab ? T("Esconder respostas") : T("Mostrar todas");
});
ouve(window, "hashchange", mostra);
ouve(document, "visibilitychange", () => document.hidden || inicio());
/*PROVA*/
document.documentElement.lang = ING ? "en" : "pt-BR";
$("#busca").placeholder = T("Buscar em tudo"); $("#busca").value = ""; busca();
for (const [s, x] of [["#busca", T("Buscar em todos os temas")], ["#abrebusca", T("Buscar")], ["#abremenu", T("Abrir menu")], ["#menu", T("Temas")], ["#achados", T("Resultado da busca")]]) $(s).setAttribute("aria-label", x);
$$(".lingua").forEach(b => {
  b.setAttribute("aria-label", ING ? "Mudar para português" : "Switch to English"); b.lang = ING ? "pt-BR" : "en";
  $$("i", b).forEach(i => i.className = i.dataset.l === LING ? "sim" : "");
  b.onclick = () => troca(ING ? "pt" : "en");
});
pinta(); mostra();
}

/* ---------- troca de língua ---------- */
let LADO = "pt", corta = new AbortController();
function troca(l) {
  /* a seção que está no alto da tela tem o mesmo endereço nas duas línguas */
  const visto = [...document.querySelectorAll("main > section:not([hidden]) :is(h3[id],.bloco)")].filter(e => e.offsetParent && e.getBoundingClientRect().top < innerHeight * .4).pop();
  const sec = visto?.closest("section").id, ordem = visto && [...visto.closest("section").querySelectorAll("h3[id],.bloco")].indexOf(visto), y = visto?.getBoundingClientRect().top;
  corta.abort(); corta = new AbortController();
  const menu = document.querySelector("#menu"), main = document.querySelector("main");
  PARTES[LADO] = [[...menu.childNodes], [...main.childNodes]];
  if (!PARTES[l]) { const m = document.importNode(document.querySelector("#outra").content, true); PARTES[l] = [[...m.querySelector("#menu-en").childNodes], [...m.querySelector("#miolo-en").childNodes]]; }
  menu.replaceChildren(...PARTES[l][0]); main.replaceChildren(...PARTES[l][1]); LADO = l;
  try { localStorage.setItem(CHL, l); } catch { }
  app(l, corta.signal);
  const n = sec && document.getElementById(sec)?.querySelectorAll("h3[id],.bloco")[ordem];
  if (n?.offsetParent) scrollBy(0, n.getBoundingClientRect().top - y);
}
let quer = "pt"; try { quer = localStorage.getItem(CHL) || "pt"; } catch { }
quer === "en" ? troca("en") : app("pt", corta.signal);
