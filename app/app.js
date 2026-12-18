{
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const temas = $$("main > section[data-tema]"), ids = temas.map(t => t.dataset.tema);
const nome = id => $(`#menu a[data-id="${id}"] span`).textContent;
const esc = s => String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const cron = JSON.parse($("#cronograma").textContent).map(([dia, titulo, horas, tipo, tem]) => ({ dia, titulo, horas, tipo, tem }));

/* ---------- datas (sempre no horário local) ---------- */
const SEM = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];
const MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const data = s => { const [a, m, d] = s.split("-").map(Number); return new Date(a, m - 1, d); };
const texto = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const curta = s => { const d = data(s); return `${SEM[d.getDay()].slice(0, 3)}, ${d.getDate()}/${MES[d.getMonth()]}`; };
const longa = s => { const d = data(s); return `${SEM[d.getDay()]}, ${d.getDate()}/${MES[d.getMonth()]}`; };
const tempo = h => h ? `${Math.floor(h) ? Math.floor(h) + "h" : ""}${h % 1 ? Math.round(h % 1 * 60) + (Math.floor(h) ? "" : " min") : ""}` : "livre";
const faltam = (a, b) => Math.round((data(b) - data(a)) / 864e5);

/* ---------- temas estudados ----------
   Fica no navegador. Quando a página abre pelo Claude, também sincroniza entre aparelhos. */
const CH = "aws-visual-v1";
let est = {}, col = null;
try { est = JSON.parse(localStorage.getItem(CH)) || {}; } catch { }
const guarda = () => { try { localStorage.setItem(CH, JSON.stringify(est)); } catch { } };
const feito = id => !!est[id]?.feito;
const voando = new Set();
async function envia(id) {
  if (!col || voando.has(id)) return;
  voando.add(id);
  const e = est[id];
  let foi = false;
  try { await col.doc(id).set({ feito: e.feito, em: e.em }); foi = true; } catch { }
  voando.delete(id);
  if (!foi) return;
  if (est[id].em === e.em) { delete est[id].pend; guarda(); }
  else if (est[id].pend) envia(id); // mudou enquanto gravava
}
function marca(id) {
  est[id] = { feito: !feito(id), em: new Date().toISOString(), pend: 1 };
  guarda(); pinta(); envia(id);
}
function pinta() {
  let n = 0;
  for (const id of ids) {
    const f = feito(id); n += f;
    $$(`[data-id="${id}"]`).forEach(a => a.classList.toggle("feito", f));
    const b = $(`#p-${id} .feitobt`); b.setAttribute("aria-pressed", f); $("span", b).textContent = f ? "Estudado" : "Marcar como estudado";
    $(`#prog i[data-t="${id}"]`).className = f ? "sim" : "";
  }
  $("#quantos").textContent = n === ids.length ? "Os 24 temas estudados" : `${n} de ${ids.length} temas estudados`;
}
(async () => {
  try {
    const [db, user] = await Promise.all([window.claude?.use?.("db"), window.claude?.use?.("user")]);
    const eu = db && user && await user.id();
    if (!eu) return;
    col = db.collection("data/users/" + eu);
    col.onSnapshot(s => {
      for (const d of s.docs) {
        const v = d.data();
        if (ids.includes(d.id) && (!est[d.id] || est[d.id].em < v.em)) est[d.id] = { feito: !!v.feito, em: String(v.em) };
      }
      guarda(); pinta();
      if (!s.metadata?.fromCache) for (const id of ids) if (est[id]?.pend) envia(id);
    }, () => { });
  } catch { }
})();

/* ---------- início e calendário ---------- */
let diaPintado = "";
function cartao(x, hj) {
  const t = x.tem[0], tag = t ? "a" : "div", h = x.dia === hj;
  return `<${tag}${t ? ` href="#${t}"` : ""} class="${h ? "hoje" : ""}"><span>${h ? "Hoje, " + curta(x.dia).split(", ")[1] : curta(x.dia)}</span><b>${esc(x.titulo)}</b><span>${esc(x.tipo)} · ${tempo(x.horas)}</span></${tag}>`;
}
function inicio() {
  const hj = texto(new Date());
  if (hj === diaPintado) return;
  diaPintado = hj;
  const p = cron[0].dia, u = cron.at(-1).dia, n = faltam(hj, p), q = faltam(hj, u), hoje = cron.find(x => x.dia === hj);
  const dias = k => k === 1 ? "1 dia" : `${k} dias`;
  let t, l;
  if (n > 0) { t = n === 1 ? "Começa amanhã" : `Faltam ${n} dias para começar`; l = `O estudo começa ${longa(p)}. Até lá, dê uma passada pelos temas e veja o que já faz sentido.`; }
  else if (q > 0) { t = hoje ? hoje.titulo : "Dia livre"; l = `${hoje?.horas ? tempo(hoje.horas) + " hoje. " : ""}${q === 1 ? "A prova é amanhã." : `Faltam ${dias(q)} para a prova.`}`; }
  else if (q === 0) { t = "Hoje é a prova"; l = "Leia o pedido no fim de cada questão antes das alternativas."; }
  else { t = "Prova feita"; l = "Os 24 temas continuam aqui para consulta."; }
  $("#titulo").textContent = t; $("#sub").textContent = l;
  const i = cron.findIndex(x => x.dia >= hj), v = i < 0 ? [] : cron.slice(i, i + 5);
  $("#prox").innerHTML = v.map(x => cartao(x, hj)).join("");
  let h = "", s = "";
  for (const x of cron) {
    const d = data(x.dia); d.setDate(d.getDate() - (d.getDay() + 6) % 7);
    if (texto(d) !== s) { if (s) h += "</div>"; s = texto(d); h += `<div class="sem"><h3>Semana de ${d.getDate()}/${MES[d.getMonth()]}</h3>`; }
    const c = x.dia === hj ? "hoje" : x.dia < hj ? "foi" : "", t = x.tem[0];
    h += `<${t ? `a href="#${t}"` : "div"} class="${c}"><span>${curta(x.dia)}</span>${t ? `<b>${esc(x.titulo)}</b>` : `<em>${esc(x.titulo)}</em>`}<span>${esc(x.tipo)}</span><span>${tempo(x.horas)}</span></${t ? "a" : "div"}>`;
  }
  $("#dias").innerHTML = h + "</div>";
}

/* ---------- navegação ---------- */
const ABAS = ["detalhes", "revisar"];
function onde() {
  const h = location.hash.slice(1);
  if (ids.includes(h)) return [h, "entender"];
  const m = h.match(/^(.+)-([a-z]+)$/);
  if (m && ids.includes(m[1]) && ABAS.includes(m[2])) return [m[1], m[2]];
  return [h === "calendario" ? h : "hoje", ""];
}
let atual = "";
function mostra() {
  const [p, aba] = onde(), k = p + aba;
  $$("main > section").forEach(s => s.hidden = s.id !== "p-" + p);
  if (aba) {
    $$(`#p-${p} .aba`).forEach(a => a.hidden = a.dataset.aba !== aba);
    $$(`#p-${p} .abas a`).forEach(a => a.dataset.aba === aba ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  }
  $$("#menu a").forEach(a => a.dataset.p === p ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $(`#menu a[aria-current]`)?.scrollIntoView({ block: "nearest" });
  document.title = aba ? `${nome(p)} · AWS Data Engineer visual` : "AWS Data Engineer visual";
  fecha(); inicio();
  if (k !== atual) {
    const troca = atual && aba && atual.startsWith(p) && ids.includes(p), ab = aba && $(`#p-${p} .abas`);
    if (troca && ab.getBoundingClientRect().top < 0) ab.scrollIntoView(); else if (!troca) scrollTo(0, 0);
    atual = k;
  }
}
const abre = () => { document.body.classList.add("aberto"); $("#abremenu").setAttribute("aria-expanded", "true"); };
const fecha = () => { document.body.classList.remove("aberto"); $("#abremenu").setAttribute("aria-expanded", "false"); };
$("#abremenu").onclick = abre; $("#veu").onclick = fecha;
$("#abrebusca").onclick = () => { abre(); setTimeout(() => $("#busca").focus(), 60); };

/* ---------- busca ---------- */
const limpa = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
let indice = null;
/* texto de um trecho, com espaço entre células e sem o desenho repetido do celular */
function lido(e) {
  const c = e.cloneNode(true);
  $$("svg.pe,h3", c).forEach(z => z.remove());
  $$("text,td,th,p,li,b,span,i,div", c).forEach(z => z.append(" "));
  return c.textContent;
}
function indexa() {
  indice = [];
  for (const t of temas) {
    const id = t.dataset.tema, n = nome(id);
    indice.push({ id, aba: "", n, t: n, x: $(".lead", t).textContent, kw: t.dataset.kw, p: 30, el: null });
    for (const a of $$(".aba", t)) {
      const s = a.dataset.aba === "entender" ? "" : "-" + a.dataset.aba;
      let it = null;
      const el = a.dataset.aba === "entender" ? $$(".bloco", a) : [...$(".corpo", a).children];
      for (const e of el) {
        const tit = e.matches(".bloco") ? $("h3", e) : e.matches("h3") ? e : null;
        if (a.dataset.aba === "revisar") {
          for (const d of $$("details", e)) indice.push({ id, aba: s, n, t: $("summary", d).textContent, x: lido(d.lastElementChild), p: 0, el: d });
          continue;
        }
        if (tit || !it) { it = { id, aba: s, n, t: tit ? tit.textContent : n, x: "", p: s ? 4 : 6, el: tit || e }; indice.push(it); }
        if (e !== tit) it.x += " " + lido(e);
      }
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
  achou = indice.map(i => {
    let p = i.p;
    for (const t of ts) {
      const a = i.lt.indexOf(t), b = i.lx.indexOf(t);
      if (a < 0 && b < 0) { if (!i.lk.includes(t)) return null; p += 6; continue; }
      p += a === 0 ? 40 : a > 0 ? 25 : new RegExp("\\b" + t.replace(/[^a-z0-9]/g, "\\$&")).test(i.lx) ? 8 : 1;
    }
    return { i, p };
  }).filter(Boolean).sort((a, b) => b.p - a.p).slice(0, 14).map(a => a.i);
  r.innerHTML = achou.length ? achou.map((i, k) => `<a href="#${i.id}${i.aba}" data-k="${k}"><b>${esc(i.t.length > 90 ? i.t.slice(0, 88) + "…" : i.t)}</b><small>${i.t === i.n ? "" : esc(i.n) + (i.aba ? ", " + i.aba.slice(1) : "") + (trecho(i, ts) ? ": " : "")}${trecho(i, ts)}</small></a>`).join("") : "<p>Nada encontrado. Tente o nome do serviço ou uma palavra mais curta.</p>";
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
addEventListener("keydown", e => {
  if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); abre(); $("#busca").focus(); }
  if (e.key === "Escape") fecha();
});

/* ---------- botões ---------- */
$$(".feitobt").forEach(b => b.onclick = () => marca(b.closest("section").dataset.tema));
$$(".perg button").forEach(b => b.onclick = () => {
  const d = $$("details", b.closest(".perg").nextElementSibling), ab = d.some(x => !x.open);
  d.forEach(x => x.open = ab); b.textContent = ab ? "Esconder respostas" : "Mostrar todas";
});
addEventListener("hashchange", mostra);
document.addEventListener("visibilitychange", () => document.hidden || inicio());
pinta(); mostra();
}
