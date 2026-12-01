const COL = ["#2f6df6", "#e8590c", "#12a150", "#9c36b5", "#c99700", "#0891b2", "#be123c"];
let GPUS = [], cur = null, per = 365, H = null;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const rub = n => n == null ? "—" : n.toLocaleString("ru-RU") + " ₽";
const fmt = d => d.slice(8) + "." + d.slice(5, 7);
const pct = (a, b) => a && b ? (a - b) / b * 100 : null;
const pc = p => { if (p == null) return ""; const c = p > 0.05 ? "up" : p < -0.05 ? "dn" : ""; return `<span class="${c}">${p > 0 ? "▲ +" : p < 0 ? "▼ " : ""}${p.toFixed(1).replace(".", ",")}%</span>`; };
const api = async p => { const r = await fetch("/api" + p); if (!r.ok) throw new Error(r.status); return r.json(); };

function renderList() {
  const q = $("#q").value.toLowerCase(), b = $("#br").value;
  $("#list").innerHTML = GPUS.filter(g => (!b || g.brand === b) && g.name.toLowerCase().includes(q)).map(g =>
    `<div class="it${g.id === cur ? " on" : ""}" data-id="${g.id}"><div>${esc(g.name)}<small>${esc(g.brand)} · ${esc(g.mem)}</small></div><div class="r">${rub(g.price)}<small>${pc(g.ch90)}</small></div></div>`
  ).join("") || '<p class="sub">Ничего не найдено</p>';
  document.querySelectorAll(".it").forEach(n => n.onclick = () => select(+n.dataset.id));
}

async function select(id) {
  cur = id; renderList();
  const [d, h] = await Promise.all([api("/gpus/" + id), api(`/gpus/${id}/history?days=365`)]);
  H = h; renderDet(d);
}

function minSeries() {
  const n = H.dates.length, out = [];
  for (let j = 0; j < n; j++) { const v = Object.values(H.series).map(a => a[j]).filter(x => x != null); out.push(v.length ? Math.min(...v) : null); }
  return out;
}

function renderDet(d) {
  const best = d.offers.find(o => o.in_stock), m = minSeries(), L = m.length - 1;
  const chip = (t, k) => `<span class="chip">${t}: ${pc(pct(m[L], m[L - k])) || "—"}</span>`;
  $("#det").innerHTML = `<div class="head"><div><h2>${esc(d.name)}</h2><span class="sub">${esc(d.brand)} · ${esc(d.mem)}</span></div></div>` +
    (best ? `<div class="best">Выгоднее всего: <b>${rub(best.price)}</b> — ${esc(best.shop)}</div>` : "") +
    `<div class="wrap"><table><thead><tr><th>Магазин</th><th>Цена</th><th>Обновлено</th><th>Наличие</th><th></th></tr></thead><tbody>` +
    d.offers.map(o => `<tr><td>${esc(o.shop)}</td><td class="price">${rub(o.price)}</td><td>${new Date(o.ts * 1000).toLocaleDateString("ru-RU")}</td><td>${o.in_stock ? '<span class="tag">В наличии</span>' : '<span class="sub" style="margin:0">Нет</span>'}</td><td><a href="${esc(o.url)}" target="_blank" rel="noopener">В магазин →</a></td></tr>`).join("") +
    `</tbody></table></div><div class="trend"><div class="th"><h3>Как менялась цена</h3><div class="per" id="per"><button data-n="90">3 мес</button><button data-n="180">6 мес</button><button data-n="365">12 мес</button></div></div><div class="chartbox" id="ch"></div><div class="chips">${chip("1 мес", 30)}${chip("3 мес", 90)}${chip("12 мес", 365)}</div></div>`;
  const b = document.querySelectorAll("#per button");
  b.forEach(k => { k.className = +k.dataset.n === per ? "on" : ""; k.onclick = () => { per = +k.dataset.n; b.forEach(z => z.className = +z.dataset.n === per ? "on" : ""); drawChart(); }; });
  drawChart();
}

function drawChart() {
  const n = per, dates = H.dates.slice(-n), names = Object.keys(H.series), all = names.map(k => H.series[k].slice(-n));
  const W = 600, Ht = 260, L = 58, R = 12, T = 14, B = 26, flat = all.flat().filter(x => x != null);
  if (!flat.length) { $("#ch").innerHTML = '<p class="sub">Истории цен пока нет</p>'; return; }
  let mn = Math.min(...flat), mx = Math.max(...flat); const pad = (mx - mn) * .12 || mx * .05; mn -= pad; mx += pad;
  const X = j => L + j * (W - L - R) / (n - 1), Y = v => T + (mx - v) / (mx - mn) * (Ht - T - B);
  let s = `<svg viewBox="0 0 ${W} ${Ht}" id="cs">`;
  for (let t = 0; t <= 4; t++) { const v = mn + (mx - mn) * t / 4, y = Y(v).toFixed(1); s += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="${L - 6}" y="${+y + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${String(Math.round(v / 100) / 10).replace(".", ",")} тыс</text>`; }
  const step = Math.ceil(n / 6);
  for (let j = 0; j < n; j += step) s += `<text x="${X(j).toFixed(1)}" y="${Ht - 8}" text-anchor="middle" font-size="11" fill="var(--muted)">${fmt(dates[j])}</text>`;
  all.forEach((a, i) => { let d = "", on = false; a.forEach((v, j) => { if (v == null) { on = false; return; } d += (on ? "L" : "M") + X(j).toFixed(1) + "," + Y(v).toFixed(1); on = true; }); s += `<path d="${d}" fill="none" stroke="${COL[i % 7]}" stroke-width="${i === 0 ? 3 : 1.8}" stroke-linejoin="round"/>`; });
  s += `<line id="vl" y1="${T}" y2="${Ht - B}" stroke="var(--muted)" stroke-dasharray="3 3" visibility="hidden"/></svg>`;
  $("#ch").innerHTML = s + '<div class="tip" id="tip"></div><div class="lg">' + names.map((k, i) => `<span><i style="background:${COL[i % 7]}"></i>${esc(k)}</span>`).join("") + "</div>";
  const svg = $("#cs"), vl = $("#vl"), tip = $("#tip");
  const mv = e => {
    const r = svg.getBoundingClientRect();
    let j = Math.round(((e.clientX - r.left) / r.width * W - L) / ((W - L - R) / (n - 1))); j = Math.max(0, Math.min(n - 1, j));
    const x = X(j); vl.setAttribute("x1", x); vl.setAttribute("x2", x); vl.setAttribute("visibility", "visible");
    const rows = names.map((k, i) => [k, all[i][j], COL[i % 7]]).filter(q => q[1] != null).sort((a, b) => a[1] - b[1]);
    tip.innerHTML = `<b>${fmt(dates[j])}.${dates[j].slice(0, 4)}</b>` + rows.map(q => `<div><i style="background:${q[2]}"></i>${esc(q[0])}: ${rub(q[1])}</div>`).join("");
    tip.style.display = "block"; const px = x / W * r.width; tip.style.left = (px > r.width / 2 ? px - tip.offsetWidth - 10 : px + 10) + "px";
  };
  svg.onpointermove = svg.onpointerdown = mv;
  svg.onpointerleave = () => { vl.setAttribute("visibility", "hidden"); tip.style.display = "none"; };
}

(async () => {
  $("#q").oninput = $("#br").onchange = renderList;
  const [meta, list] = await Promise.all([api("/meta"), api("/gpus")]);
  GPUS = list;
  $("#note").textContent = meta.demo ? "⚠️ Сейчас показаны демо-данные (не реальные цены)." : "Обновлено: " + new Date(meta.updated * 1000).toLocaleString("ru-RU");
  const g = GPUS.find(x => x.name === "RTX 3060 Ti") || GPUS[0];
  if (g) select(g.id); else $("#det").innerHTML = '<p class="sub" style="padding:16px">Каталог пуст. Запусти: python -m app.cli seed-demo</p>';
  renderList();
})();
