/* ---------- questões, simulados e mapa da prova ---------- */
const banco = JSON.parse($("#questoes").textContent), LETRA = "ABCDE";
const DOM = { 1: "Ingerir e transformar", 2: "Guardar dados", 3: "Operar e monitorar", 4: "Segurança e governança" };
const certas = q => q.a.map((a, k) => a[2] ? k : -1).filter(k => k >= 0);
const acertou = (q, r) => !!r && String([...r].sort()) === String(certas(q));
const cria = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h != null) e.innerHTML = h; return e; };

/* Desenha uma questão. aberta: já mostra o gabarito. mudou(r): chamado a cada escolha. */
function questao(q, rot, r, aberta, mudou) {
  const cx = cria("div", "qt"), n = certas(q).length; r = [...(r || [])];
  if (rot) cx.append(cria("p", "qn", rot));
  cx.append(cria("p", "enun", q.q));
  const lista = cria("div", "alts"); cx.append(lista);
  q.a.forEach(([t, p], k) => {
    const b = cria("button", "alt", `<i>${LETRA[k]}</i><span>${t}<em hidden>${p}</em></span>`); b.type = "button"; lista.append(b);
    b.onclick = () => {
      if (cx.dataset.fim) return;
      if (r.includes(k)) r = r.filter(x => x !== k); else r = n === 1 ? [k] : [...r, k].slice(-n);
      pinta(); mudou?.(r);
    };
  });
  const pinta = () => $$(".alt", lista).forEach((b, k) => b.setAttribute("aria-pressed", r.includes(k)));
  cx.abre = () => {
    cx.dataset.fim = 1;
    $$(".alt", lista).forEach((b, k) => { b.classList.add(q.a[k][2] ? "certa" : r.includes(k) ? "errada" : "fora"); $("em", b).hidden = false; b.setAttribute("aria-disabled", "true"); });
    cx.append(cria("p", "qr", `<b>${!r.length ? "Sem resposta." : acertou(q, r) ? "Certo." : "Errado."}</b> Assunto: <a href="#${q.t}">${esc(nome(q.t))}</a>. Guia: ${q.h.join(", ")}.`));
  };
  cx.resposta = () => r; cx.falta = () => n - r.length;
  pinta(); if (aberta) cx.abre();
  return cx;
}
/* Questão de treino: escolhe, confere, vê a explicação. */
function treino(q, rot, depois) {
  const cx = questao(q, rot, [], false, () => { bt.disabled = cx.falta() > 0; });
  const bt = cria("button", "feitobt", "Conferir"); bt.type = "button"; bt.disabled = true; cx.append(bt);
  bt.onclick = () => { bt.remove(); cx.abre(); depois?.(acertou(q, cx.resposta())); };
  return cx;
}
$$(".qz").forEach(z => {
  const qs = banco.temas.filter(q => q.t === z.dataset.tema);
  qs.forEach((q, k) => z.append(treino(q, `Questão ${k + 1} de ${qs.length}`)));
});

/* ---------- cartões dos simulados e treino sorteado ---------- */
const SIMS = [["Simulado 1", "Em português. Mede o conteúdo. Faça quando terminar os 24 temas."], ["Simulado 2", "Em inglês, no estilo da prova, com explicação em português. Faça duas semanas antes."], ["Simulado 3", "Em inglês, com questões que não aparecem nos outros. Guarde para a última semana."]];
const porc = (a, t) => Math.round(100 * a / t);
const minuto = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
function cartoes() {
  const c = $("#cartoes"); c.replaceChildren();
  const g = cria("div", "sims"); c.append(g);
  SIMS.forEach(([t, x], k) => {
    const m = est[`_sim${k + 1}`], a = est[`_and${k + 1}`], an = a?.r && !a.fim;
    g.append(cria("a", "sim", `<b>${t}</b><p>${x}</p><dl><div><dt>Questões</dt><dd>65</dd></div><div><dt>Melhor</dt><dd>${m ? porc(m.melhor, 65) + "%" : "ainda não fez"}</dd></div></dl><span>${an ? `Continuar, ${Object.keys(a.r).length} respondidas` : m ? "Ver resultado ou refazer" : "Começar"}</span>`));
    g.lastChild.href = `#simulado-${k + 1}`;
  });
  const t = cria("div", "parte", `<h2>Treino sorteado</h2><p>Dez questões dos temas, com a explicação na hora. Sem cronômetro e sem nota guardada.</p><div class="filtros"></div><div class="qz"></div>`); c.append(t);
  const z = $(".qz", t), f = $(".filtros", t);
  [["Todos os assuntos", () => true], ...Object.entries(DOM).map(([d, n]) => [n, q => q.d == d])].forEach(([n, ok]) => {
    const b = cria("button", "filtro", n); b.type = "button"; f.append(b);
    b.onclick = () => {
      $$(".filtro", f).forEach(x => x.setAttribute("aria-pressed", x === b)); z.replaceChildren();
      const s = banco.temas.filter(ok).map(q => [Math.random(), q]).sort((x, y) => x[0] - y[0]).slice(0, 10).map(x => x[1]);
      let feitas = 0, boas = 0; const pl = cria("p", "placar", "");
      s.forEach((q, k) => z.append(treino(q, `${k + 1} de ${s.length}`, c => { feitas++; boas += c; pl.textContent = `${boas} certas em ${feitas} respondidas.`; })));
      z.append(pl);
    };
  });
}

/* ---------- simulado cronometrado ---------- */
let relogio = 0, simAtual = 0;
const salva = (id, v) => { est[id] = { ...v, em: new Date().toISOString(), pend: 1 }; guarda(); clearTimeout(salva[id]); salva[id] = setTimeout(() => envia(id), 4000); };
function simulado(n) {
  const alvo = $("#p-simulado"), id = `_and${n}`, qs = banco.sim[n - 1], [tit] = SIMS[n - 1]; simAtual = n;
  clearInterval(relogio); alvo.dataset.nome = tit; alvo.replaceChildren();
  let a = est[id];
  if (!a?.r) {
    alvo.append(cria("h1", "", tit), cria("p", "lead", n > 1 ? "65 questões em inglês, com os pesos da prova. As explicações, no fim, são em português." : "65 questões em português, com os pesos da prova. As explicações aparecem no fim."));
    alvo.append(cria("div", "prosa", `<ul style="margin-top:28px"><li>Faça de uma vez, sem consultar nada.</li><li>Se fechar a página, o tempo para, e você continua de onde estava.</li><li>Pode marcar questões para rever antes de entregar.</li><li>O alvo é <b>80%</b>. A nota oficial usa outra escala, então não há conversão exata.</li></ul>`));
    const f = cria("div", "filtros"); alvo.append(f);
    for (const [t, m] of [["Começar, com 160 minutos (ESL +30)", 160], ["Começar, com 130 minutos", 130]]) { const b = cria("button", "feitobt" + (m === 160 ? " cheio" : ""), t); b.type = "button"; f.append(b); b.onclick = () => { salva(id, { r: {}, m: [], g: 0, lim: m, q: 0 }); simulado(n); scrollTo(0, 0); }; }
    return;
  }
  if (a.fim) return resultado(n);
  let k = a.q || 0;
  const barra = cria("div", "bsim", `<b></b><span id="rel"></span><button type="button">Entregar</button>`), corpo = cria("div"), mapa = cria("div", "msim"), pe = cria("div", "psim", `<button type="button" class="feitobt">Anterior</button><button type="button" class="feitobt rever"></button><button type="button" class="feitobt cheio">Próxima</button>`);
  alvo.append(barra, corpo, pe, cria("p", "nota msimt", "Cheio: respondida. Com ponto: marcada para rever."), mapa);
  const [ant, rever, prox] = $$("button", pe), grava = () => salva(id, a = { r: a.r, m: a.m, g: a.g, lim: a.lim, q: k });
  const tempo = () => { const s = Math.max(0, a.lim * 60 - a.g); $("#rel").textContent = `${minuto(s)} restantes`; barra.classList.toggle("fimt", s < 600); };
  qs.forEach((_, j) => { const b = cria("button", "", j + 1); b.type = "button"; b.setAttribute("aria-label", `Ir à questão ${j + 1}`); b.onclick = () => vai(j); mapa.append(b); });
  function marcas() {
    [...mapa.children].forEach((b, j) => { b.className = (a.r[j]?.length ? "sim" : "") + (a.m.includes(j) ? " mk" : ""); j === k ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"); });
    $("b", barra).textContent = `${tit}: questão ${k + 1} de ${qs.length}`; rever.textContent = a.m.includes(k) ? "Tirar a marca" : "Marcar para rever"; rever.setAttribute("aria-pressed", a.m.includes(k));
    ant.disabled = !k; prox.textContent = k === qs.length - 1 ? "Entregar" : "Próxima";
  }
  function vai(j) { k = j; corpo.replaceChildren(questao(qs[k], "", a.r[k], false, r => { r.length ? a.r[k] = r : delete a.r[k]; grava(); marcas(); })); marcas(); grava(); scrollTo(0, 0); }
  function entrega(forca) {
    const v = qs.length - Object.keys(a.r).length;
    if (!forca && !barra.dataset.certeza) { barra.dataset.certeza = 1; const p = cria("p", "aviso", `${v ? `Faltam ${v} questões sem resposta. ` : ""}Clique em Entregar de novo para ver o resultado.`); barra.after(p); setTimeout(() => { p.remove(); delete barra.dataset.certeza; }, 6000); scrollTo(0, 0); return; }
    clearInterval(relogio);
    const boas = qs.filter((q, j) => acertou(q, a.r[j])).length, m = est[`_sim${n}`];
    salva(id, { r: a.r, m: a.m, g: a.g, lim: a.lim, fim: 1 });
    salva(`_sim${n}`, { melhor: Math.max(boas, m?.melhor || 0), ultimo: boas, vezes: (m?.vezes || 0) + 1 });
    pronto(); resultado(n); scrollTo(0, 0);
  }
  ant.onclick = () => vai(k - 1); prox.onclick = () => k === qs.length - 1 ? entrega() : vai(k + 1);
  rever.onclick = () => { a.m = a.m.includes(k) ? a.m.filter(x => x !== k) : [...a.m, k]; grava(); marcas(); };
  $("button", barra).onclick = () => entrega();
  vai(k); tempo();
  relogio = setInterval(() => {
    if (alvo.hidden || document.hidden || simAtual !== n) return;
    a.g++; tempo(); if (a.g % 15 === 0) grava(); if (a.g >= a.lim * 60) entrega(true);
  }, 1000);
}
function resultado(n) {
  const alvo = $("#p-simulado"), a = est[`_and${n}`], qs = banco.sim[n - 1], boas = qs.filter((q, j) => acertou(q, a.r[j])).length, p = porc(boas, qs.length);
  clearInterval(relogio); alvo.replaceChildren();
  alvo.append(cria("p", "onde", `${SIMS[n - 1][0]}, em ${Math.round(a.g / 60)} minutos`), cria("h1", "", `${boas} de ${qs.length} certas, ${p}%`));
  alvo.append(cria("p", "lead", p >= 80 ? "Passou do alvo de 80%. Reveja os erros mesmo assim, e as que acertou sem certeza." : p >= 65 ? "Perto. Estude os assuntos que mais erraram abaixo e refaça em alguns dias." : "Ainda não. Volte aos temas com mais erros antes de refazer, para não decorar as respostas."));
  const d = cria("div", "pronto"); d.append(cria("h2", "", "Por domínio"));
  for (const x in DOM) { const l = qs.map((q, j) => [q, a.r[j]]).filter(([q]) => q.d == x), c = l.filter(([q, r]) => acertou(q, r)).length; d.append(cria("div", c / l.length >= .8 ? "ok" : "", `<span>${x}. ${DOM[x]}</span><i><u style="width:${porc(c, l.length)}%"></u></i><b>${c} de ${l.length}</b>`)); }
  alvo.append(d);
  const er = {}; qs.forEach((q, j) => { if (!acertou(q, a.r[j])) er[q.t] = (er[q.t] || 0) + 1; });
  const lt = Object.entries(er).sort((x, y) => y[1] - x[1]).slice(0, 6);
  if (lt.length) alvo.append(cria("p", "nota", `<b>Estude primeiro:</b> ${lt.map(([t, c]) => `<a href="#${t}-detalhes">${esc(nome(t))}</a> (${c})`).join(", ")}.`));
  const f = cria("div", "filtros"), z = cria("div", "qz"); alvo.append(f, z);
  const mostraQ = ok => { z.replaceChildren(); const l = qs.map((q, j) => [q, j]).filter(([q, j]) => ok(q, j)); l.forEach(([q, j]) => z.append(questao(q, `Questão ${j + 1}${a.m.includes(j) ? ", marcada" : ""}`, a.r[j], true))); if (!l.length) z.append(cria("p", "nota", "Nenhuma questão aqui.")); };
  [["Erradas", (q, j) => !acertou(q, a.r[j])], ["Marcadas", (q, j) => a.m.includes(j)], ["Todas", () => true]].forEach(([t, ok], i) => { const b = cria("button", "filtro", t); b.type = "button"; b.setAttribute("aria-pressed", !i); f.append(b); b.onclick = () => { $$(".filtro", f).forEach(x => x.setAttribute("aria-pressed", x === b)); mostraQ(ok); }; });
  const re = cria("button", "filtro sep", "Refazer do zero"); re.type = "button"; f.append(re); re.onclick = () => { salva(`_and${n}`, {}); simulado(n); scrollTo(0, 0); };
  mostraQ((q, j) => !acertou(q, a.r[j]));
}

/* ---------- mapa da prova ---------- */
const sabe = () => new Set((est._guia?.s || "").split(" ").filter(Boolean));
function pronto() {
  const s = sabe(), v = {
    temas: [ids.filter(feito).length, 24, 24, ""], guia: [s.size, 120, 110, ""], labs: [labs.filter(feito).length - (feito("lab-0") ? 1 : 0), 7, 7, ""],
    sim1: [est._sim1 ? porc(est._sim1.melhor, 65) : 0, 100, 80, "%"], sim2: [est._sim2 ? porc(est._sim2.melhor, 65) : 0, 100, 80, "%"] };
  let ok = 0;
  for (const [k, [n, t, al, u]] of Object.entries(v)) {
    const l = $(`[data-alvo=${k}]`); l.className = n >= al ? "ok" : ""; ok += n >= al;
    $("u", l).style.width = porc(n, t) + "%"; $("b", l).textContent = u ? `${n}%, alvo ${al}%` : `${n} de ${t}${al < t ? `, alvo ${al}` : ""}`;
  }
  $("#veredito").innerHTML = ok === 5 ? "<b>Os cinco critérios estão cumpridos.</b> Falta a prova de fora: faça o simulado oficial da AWS, no Skill Builder. Se passar nele com folga, marque a data." : `<b>${ok} de 5 critérios cumpridos.</b> Com os cinco, e um bom resultado no simulado oficial da AWS, você chega à prova preparado. Nenhum material garante a aprovação.`;
  $$("[data-hab]").forEach(c => c.checked = s.has(c.dataset.hab));
}
$("#p-mapa").addEventListener("change", e => {
  const c = e.target.closest("[data-hab]"); if (!c) return;
  const s = sabe(); c.checked ? s.add(c.dataset.hab) : s.delete(c.dataset.hab); salva("_guia", { s: [...s].join(" ") }); pronto();
});
