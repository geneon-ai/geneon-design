(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const DATA = JSON.parse($('#data').textContent);
const INK = '#0F172A', SKY = '#38BDF8', WHITE = '#FFFFFF', YEL = '#FACC15';

/* コピー・ダウンロード・通知 */
let tt;
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.dataset.on = 'true'; clearTimeout(tt); tt = setTimeout(() => { t.dataset.on = 'false'; }, 2000); }
async function copy(text, name) {
  let ok = true;
  try { await navigator.clipboard.writeText(text); } catch {
    const a = document.createElement('textarea'); a.value = text; a.style.cssText = 'position:fixed;top:0;opacity:0';
    document.body.append(a); a.select(); ok = document.execCommand('copy'); a.remove();
  }
  toast(ok ? `${name} をコピーしました` : 'コピーできませんでした。手動で選択してください');
}
function save(name, text, type) {
  const u = URL.createObjectURL(new Blob([text], { type })), a = document.createElement('a');
  a.href = u; a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 1000);
  toast(`${name} を保存しました`);
}
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  const d = b.dataset;
  if (d.copy) copy(d.copy, d.copy);
  if (d.copyDoc) copy(DATA.docs[d.copyDoc], d.copyDoc);
  if (d.dlDoc) save(d.dlDoc, DATA.docs[d.dlDoc], 'text/markdown;charset=utf-8');
  if (d.copyEl) copy($('#' + d.copyEl).textContent, 'コマンド');
  if (d.icon) copy(DATA.icons[d.icon], `${d.icon}.svg`);
});
$('#dl-sprite').onclick = () => save('geneon-icons-sprite.svg', DATA.sprite, 'image/svg+xml');

/* 目次 */
const side = $('#side'), menu = $('#menu'), scrim = $('#scrim');
function drawer(open) { side.dataset.open = open; menu.setAttribute('aria-expanded', open); scrim.hidden = !open; if (open) $('nav a', side).focus(); }
menu.onclick = () => drawer(side.dataset.open !== 'true');
scrim.onclick = () => { drawer(false); menu.focus(); };
side.addEventListener('click', e => { if (e.target.closest('a')) drawer(false); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && side.dataset.open === 'true') { drawer(false); menu.focus(); } });
matchMedia('(min-width:1024px)').addEventListener('change', () => drawer(false));
const secs = $$('[data-sec]'), links = $$('#side nav a');
function spy() {
  const end = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
  const cur = end ? secs.at(-1) : secs.filter(s => s.getBoundingClientRect().top <= innerHeight * .3).pop() || secs[0];
  links.forEach(a => a.hash === '#' + cur.id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
}
addEventListener('scroll', spy, { passive: true }); spy();

/* タブ(role=tablist)と押しボタン群 */
$$('[role=tablist]').forEach(list => {
  const tabs = $$('[role=tab]', list);
  const pick = t => tabs.forEach(x => { const on = x === t; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1; $('#' + x.getAttribute('aria-controls')).hidden = !on; });
  tabs.forEach((t, i) => {
    t.onclick = () => pick(t);
    t.onkeydown = e => { const k = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (k) { const n = tabs[(i + k + tabs.length) % tabs.length]; pick(n); n.focus(); } };
  });
  pick(tabs.find(t => t.getAttribute('aria-selected') === 'true'));
});
function group(el, fn) {
  const bs = $$('button', el);
  bs.forEach(b => b.addEventListener('click', () => { bs.forEach(x => x.setAttribute('aria-pressed', x === b)); fn(b.value); }));
}

/* 写真は 1 回だけ埋め込み、SVG 側は参照する */
$$('[data-ph]').forEach(i => i.setAttribute('href', $('#ph-' + i.dataset.ph).src));

/* ロゴ標本 */
$$('.lab').forEach(lab => {
  const k = lab.dataset.lab, m = DATA.logos[k], st = $('.lab-stage', lab), cl = $('.clear', lab), note = $('.lab-note', lab);
  const s = { bg: 'white', w: +lab.dataset.w };
  const draw = () => {
    const h = s.w / m.ratio, c = s.bg === 'ink' ? WHITE : INK;
    st.dataset.bg = s.bg; cl.style.setProperty('--w', s.w + 'px'); cl.style.setProperty('--h', h + 'px');
    $('.t', cl).textContent = `0.5× = ${(h / 2).toFixed(1)}px`; $('.b', cl).textContent = `${s.w} × ${h.toFixed(1)}px`;
    note.textContent = s.bg === 'sky' ? '水色の上は墨ロゴに固定しています。白ロゴは 2.1:1 で禁止です。' : s.bg === 'ink' ? '墨の上は白抜きにします（17.9:1）。' : '白の上は墨ロゴにします（17.9:1）。';
    s.svg = m.svg.replaceAll(INK, c); s.name = `${m.file}-${c === INK ? 'ink' : 'white'}.svg`;
  };
  group($('[data-g=bg]', lab), v => { s.bg = v; draw(); });
  group($('[data-g=w]', lab), v => { s.w = +v; draw(); });
  $('[data-clear]', lab).onclick = e => { const on = cl.dataset.on !== 'true'; cl.dataset.on = on; e.currentTarget.setAttribute('aria-pressed', on); };
  $('[data-svgcopy]', lab).onclick = () => copy(s.svg, s.name);
  $('[data-svgdl]', lab).onclick = () => save(s.name, s.svg, 'image/svg+xml');
  draw();
});

/* 64×64 バイナリ銅箔。種が同じなら必ず同じ形になる */
function rng(s) { return () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff; }
/* 値 1 = 銅箔、2 = 給電路(主電流の経路)。fine は 1 升単位の細部を足す */
function topo(kind, seed, rough, fine) {
  const g = Array.from({ length: 64 }, () => new Uint8Array(64));
  const f = (x0, y0, x1, y1, v = 1) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) g[y][x] = v; };
  const keep = [];
  if (kind === 'bpf') {
    for (let i = 0; i < 5; i++) f(10 + i * 9, i % 2 ? 6 : 16, 16 + i * 9, i % 2 ? 48 : 58);
    keep.push([0, 30, 10, 34], [52, 30, 64, 34]);
  } else if (kind === 'patch') {
    /* 4px 升の銅箔を上下対称に抜き、左から給電する */
    const q = rng(seed * 31 + 5);
    for (let y = 0; y < 7; y++) for (let x = 0; x < 12; x++) if (q() < .66) { f(12 + x * 4, 4 + y * 4, 16 + x * 4, 8 + y * 4); f(12 + x * 4, 56 - y * 4, 16 + x * 4, 60 - y * 4); }
    keep.push([0, 30, 60, 34]);
  } else {
    for (let r = 0; r < 2; r++) for (let c = 0; c < 4; c++) f(2 + c * 16, 4 + r * 22, 14 + c * 16, 16 + r * 22);
    for (let c = 0; c < 4; c++) keep.push([7 + c * 16, 16, 9 + c * 16, 48]);
    keep.push([7, 46, 25, 48], [39, 46, 57, 48], [15, 48, 17, 55], [47, 48, 49, 55], [15, 53, 49, 55], [31, 55, 33, 64]);
  }
  const r = rng(seed), o = g.map(a => a.slice()), at = (x, y) => (o[y] && o[y][x]) || 0;
  for (let y = 2; y < 62; y += 2) for (let x = 2; x < 62; x += 2) {
    const n = at(x - 2, y) + at(x + 2, y) + at(x, y - 2) + at(x, y + 2), v = at(x, y), q = r();
    if (v && n < 4 && q < rough) f(x, y, x + 2, y + 2, 0);
    if (!v && n > 0 && q < rough * .7) f(x, y, x + 2, y + 2);
  }
  if (fine) { /* 角の升を 1 つだけ落とす・足す */
    const b = g.map(a => a.slice()), on = (x, y) => b[y][x];
    for (let y = 1; y < 63; y++) for (let x = 1; x < 63; x++) { const n = on(x - 1, y) + on(x + 1, y) + on(x, y - 1) + on(x, y + 1); if (n === 2 && r() < .35) g[y][x] = on(x, y) ? 0 : 1; }
  }
  keep.forEach(k => f(...k, 2));
  return g;
}
function cells(g, test = v => v, w = g[0].length, h = g.length) {
  let d = '';
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (test(g[y][x])) { const s = x; while (x < w && test(g[y][x])) x++; d += `M${s} ${y}h${x - s}v1h${s - x}z`; }
  return d;
}
$('#hero-topo path').setAttribute('d', cells(topo('patch', 7, .3)));
$('#em-topo path').setAttribute('d', cells(topo('array', 5, .2)));
$$('[data-topo]').forEach(p => p.setAttribute('d', cells(topo(p.dataset.topo, 7, .3))));

/* FDTD 波面: 2 波源の干渉を 4 値に量子化 */
{
  const a = Array.from({ length: 32 }, (_, y) => Array.from({ length: 64 }, (_, x) => {
    const r1 = Math.hypot(x - 14, y - 16), r2 = Math.hypot(x - 50, y - 16);
    const e = Math.cos(r1 * .8) / (1 + r1 * .05) + Math.cos(r2 * .8) / (1 + r2 * .05), v = Math.abs(e);
    return v > 1.05 ? 3 : v > .65 ? 2 : v > .3 ? 1 : 0;
  }));
  $('#em-fdtd').innerHTML = [[1, SKY], [2, WHITE], [3, YEL]].map(([k, c]) => `<path fill="${c}" d="${cells(a, v => v === k)}"/>`).join('');
}

/* RF Configurator(すべて SAMPLE SPEC) */
const P = {
  bpf: { f0: 2.45, span: .8, w: .05, poles: [-.085, 0, .085], name: 'bpf_2g45', label: '2.45 GHz BPF', size: '18.0 mm 角', seed: 21 },
  patch: { f0: 5.8, span: 1.2, w: .075, poles: [0], name: 'patch_5g80', label: '5.80 GHz PATCH', size: '16.0 mm 角', seed: 7 },
  array: { f0: 28, span: 5, w: .42, poles: [-.55, 0], name: 'array_28g0', label: '28.0 GHz ARRAY', size: '21.4 mm 角', seed: 33 }
};
const S = {
  mom: { label: '2.5D MoM', over: 1.6, time: 4.2, mesh: 8, flag: 'mom25d', iter: 12 },
  fdtd: { label: '3D FDTD', over: .9, time: 38.5, mesh: 4, flag: 'fdtd3d', iter: 6 },
  sur: { label: 'SURROGATE', over: .4, time: .3, mesh: 0, flag: 'surrogate', iter: 40 }
};
const c = { f: 'patch', s: 'mom', t: '20' };
const c0 = { ...c }, con = $('#con'), neg = v => v.toFixed(1).replace('-', '−'), db = v => neg(v) + ' dB';
const SIZE = { bpf: 18, patch: 16, array: 21.4 }, FLOOR = -40;
function s11(p, depth, f) { return -.5 - (depth - .5) * Math.max(...p.poles.map((o, i) => (p.poles.length > 1 && o ? .86 : 1) / (1 + ((f - p.f0 - o) / p.w) ** 2))); }
/* S21: BPF は通過特性、アンテナは隣接プローブとの結合。Meas: S11 を少しずらして波打たせた「実測の見本」 */
function s21(p, f) { const x = f - p.f0; return p.poles.length === 3 ? -1.1 - 10 * Math.log10(1 + (x / .17) ** 6) : -17 - 8 * Math.log10(1 + (x / (p.w * 1.6)) ** 2); }
function meas(p, depth, f) { const x = (f - p.f0) / p.span; return Math.min(-.2, s11(p, depth - 1.2, f + p.span * .012) + .5 * Math.sin(x * 47) + .3 * Math.sin(x * 113 + 1)); }
let V = null, cur = null, pos = [32, 31]; /* V = いま描いているプロット、cur = 読み取り周波数、pos = 読み取り升 */
const X = f => V.L + (f - V.F0) / V.p.span * (V.W - V.L - V.R), Y = v => V.T + Math.max(v, FLOOR) / FLOOR * (V.H - V.T - V.B);
function render() {
  const p = P[c.f], s = S[c.s], t = +c.t, depth = t + s.over, peak = s11(p, depth, p.f0), fx = c.f === 'array' ? 1 : 2;
  const g = topo(c.f, p.seed + t, .12 + t / 100, true), fill = g.reduce((a, r) => a + r.reduce((x, y) => x + (y > 0), 0), 0) / 4096;
  $('#topo-p').setAttribute('d', cells(g)); $('#topo-hot').setAttribute('d', cells(g, v => v === 2));
  let m = ''; if (s.mesh) for (let i = s.mesh; i < 64; i += s.mesh) m += `M${i} 0V64M0 ${i}H64`;
  $('#topo-m').setAttribute('d', m); $('#topo-n').textContent = `Cu ${(fill * 100).toFixed(1)}%`;
  let lo = p.f0, hi = p.f0; const st = p.span / 2000;
  while (s11(p, depth, lo - st) <= -10) lo -= st; while (s11(p, depth, hi + st) <= -10) hi += st;

  const svg = $('#s11'), W = Math.max(260, svg.clientWidth), H = Math.max(240, svg.clientHeight);
  V = { p, depth, g, W, H, L: 48, R: 16, T: 16, B: 44, F0: p.f0 - p.span / 2 };
  if (cur === null || Math.abs(cur - p.f0) > p.span / 2) cur = p.f0;
  const line = fn => { let d = ''; for (let i = 0; i <= 480; i++) { const f = V.F0 + p.span * i / 480; d += `${i ? 'L' : 'M'}${X(f).toFixed(1)} ${Y(fn(f)).toFixed(1)}`; } return d; };
  let o = '', hot = '';
  for (let v = 0; v >= FLOOR; v -= 5) o += `<path class="${v % 10 ? 'gr2' : 'gr'}" d="M${V.L} ${Y(v)}H${W - V.R}"/>` + (v % 10 ? '' : `<text x="${V.L - 8}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`);
  for (let i = 0; i <= 8; i++) { const f = V.F0 + p.span * i / 8; o += `<path class="${i % 2 ? 'gr2' : 'gr'}" d="M${X(f)} ${V.T}V${H - V.B}"/>` + (i % 2 ? '' : `<text x="${X(f)}" y="${H - V.B + 16}" text-anchor="${i === 8 ? 'end' : 'middle'}">${f.toFixed(fx)}</text>`); }
  for (let i = 0; i <= 480; i++) { const f = V.F0 + p.span * i / 480, v = s11(p, depth, f); if (v <= -10) hot += `${hot ? 'L' : 'M'}${X(f).toFixed(1)} ${Y(v).toFixed(1)}`; }
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.innerHTML = o + `<path class="ax" d="M${V.L} ${V.T}V${H - V.B}H${W - V.R}"/><text x="${(V.L + W - V.R) / 2}" y="${H - 8}" text-anchor="middle">周波数 [GHz]</text><text transform="translate(12 ${(V.T + H - V.B) / 2}) rotate(-90)" text-anchor="middle">振幅 [dB]</text>`
    + `<path class="tr tr-target" d="M${V.L} ${Y(-t)}H${W - V.R}"/><path class="tr tr-s21 app-only" d="${line(f => s21(p, f))}"/><path class="tr tr-meas app-only" d="${line(f => meas(p, depth, f))}"/>`
    + `<path class="tr tr-s11" d="${line(f => s11(p, depth, f))}"/><path class="hot" d="${hot}"/><rect class="mk" x="${X(p.f0) - 4}" y="${Y(peak) - 4}" width="8" height="8"/><path class="tr-cur" id="cur"/>`;
  const spec = [['S11（中心）', db(peak)], ['中心周波数', p.f0.toFixed(2) + ' GHz'], ['−10 dB 帯域', Math.round((hi - lo) * 1000) + ' MHz'], ['計算時間', s.time.toFixed(1) + ' s'], ['基板', 'εr 3.66'], ['外形', p.size]];
  $('#specs').innerHTML = spec.map(([a, b], i) => `<div${i ? '' : ' class="is-selected"'}><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  const k = x => `<span class="gn-tok-key">${x}</span>`, q = x => `<span class="gn-tok-str">${x}</span>`;
  $('#cli').innerHTML = `$ geneon solve --f0 ${q(p.f0.toFixed(2) + 'GHz')} --solver ${q(s.flag)} --s11 ${q('-' + t + 'dB')}\n${k('[grid]')}  64×64 binary / εr 3.66 / Cu 18μm\n${k('[solve]')} ${s.label} / ${s.iter} iter / ${s.time.toFixed(1)} s\n${k('[check]')} S11 ${db(peak)} @ ${p.f0.toFixed(2)} GHz → PASS\n${k('[out]')}   ${p.name}_s${t}.gbr → GERBER READY\n<span class="gn-tok-dim"># SAMPLE DATA: 表示用の見本で、実測値ではありません</span>`;
  $('#con-file').textContent = `${p.name}_s${t}`; $('#st').textContent = `READY ${s.label} ${s.time.toFixed(1)} s`;
  read(); probe();
}
function read() {
  const { p, depth, H, T, B } = V, x = X(cur).toFixed(1);
  $('#cur').setAttribute('d', `M${x} ${T}V${H - B}`);
  $('#con-cur').value = cur.toFixed(3);
  $('#read').innerHTML = `<span>CURSOR ${cur.toFixed(3)} GHz</span><span>S11 ${neg(s11(p, depth, cur))}</span><span class="app-only">S21 ${neg(s21(p, cur))}</span><span class="app-only">Meas ${neg(meas(p, depth, cur))}</span><span>dB</span>`;
}
function probe() {
  const [x, y] = pos, mm = v => ((v + .5) / 64 * SIZE[c.f]).toFixed(2), v = V.g[y][x];
  $('#topo-c').setAttribute('d', `M${x + .5} 0V${y}M${x + .5} ${y + 1}V64M0 ${y + .5}H${x}M${x + 1} ${y + .5}H64M${x} ${y}h1v1h-1z`);
  $('#topo-r').textContent = `x ${mm(x)} y ${mm(y)} mm / ${v ? 'Cu' : '基材'}`;
}
/* 読み取り: 指す・なぞる・矢印キー */
{
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), sv = $('#s11'), tp = $('#topo');
  const setF = f => { cur = clamp(f, V.F0, V.F0 + V.p.span); read(); }, setP = (x, y) => { pos = [clamp(x, 0, 63), clamp(y, 0, 63)]; probe(); };
  const onF = e => { const b = sv.getBoundingClientRect(); setF(V.F0 + ((e.clientX - b.left) * V.W / b.width - V.L) / (V.W - V.L - V.R) * V.p.span); };
  const onP = e => { const b = tp.getBoundingClientRect(); setP(Math.floor((e.clientX - b.left) / b.width * 70 - 5), Math.floor((e.clientY - b.top) / b.height * 70 - 1)); };
  ['pointermove', 'pointerdown'].forEach(t => { sv.addEventListener(t, onF); tp.addEventListener(t, onP); });
  $('#con-cur').onchange = e => { const f = parseFloat(e.target.value); setF(Number.isFinite(f) ? f : cur); }; /* 範囲外は端に丸め、数でなければ元へ戻す */
  sv.addEventListener('keydown', e => { const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { e.preventDefault(); setF(cur + k * V.p.span / 240); } });
  tp.addEventListener('keydown', e => { const k = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (k) { e.preventDefault(); setP(pos[0] + k[0], pos[1] + k[1]); } });
  let g = ''; for (let i = 0; i <= 64; i++) g += `M${i} 0V64M0 ${i}H64`;
  $('#topo-g').setAttribute('d', g); $('#topo-g2').setAttribute('d', g);
  $('#topo-ax').innerHTML = [0, 16, 32, 48, 64].map(i => `<text x="${i}" y="67" text-anchor="${i ? i === 64 ? 'end' : 'middle' : 'start'}">${i}</text><text x="-1" y="${i ? i === 64 ? 64 : i + .7 : 1.6}" text-anchor="end">${i}</text>`).join('');
}
$$('[data-cfg]').forEach(el => group(el, v => { c[el.dataset.cfg] = v; render(); }));
$('#con-reset').onclick = () => { for (const k in c0) $(`[data-cfg=${k}] [value='${c0[k]}']`).click(); pos = [32, 31]; cur = null; render(); };
$('#con-csv').onclick = () => {
  let t = '# SAMPLE DATA\nfreq_GHz,S11_dB,S21_dB,Meas_dB\n';
  for (let i = 0; i <= 240; i++) { const f = V.F0 + V.p.span * i / 240; t += [f.toFixed(4), s11(V.p, V.depth, f).toFixed(2), s21(V.p, f).toFixed(2), meas(V.p, V.depth, f).toFixed(2)].join() + '\n'; }
  save($('#con-file').textContent + '.csv', t, 'text/csv');
};
$('#con-run').onclick = e => { const b = e.currentTarget; if (b.getAttribute('aria-busy')) return; b.setAttribute('aria-busy', 'true'); $('#st').textContent = '計算中'; setTimeout(() => { b.removeAttribute('aria-busy'); render(); }, 700); };

/* 見た目の切替と、Brand 版との実測比較 */
const wear = v => { con.dataset.surface = v === 'brand' ? 'brand' : 'app'; if (v === 'brand') delete con.dataset.theme; else con.dataset.theme = v; };
let skin = 'dark';
group($('#skin'), v => { skin = v; wear(v); render(); });
function compare() {
  const at = v => { wear(v); const g = (s, p) => getComputedStyle($(s))[p], sh = g('#con', 'boxShadow'); return [g('#con', 'borderTopWidth'), sh === 'none' ? 'なし' : sh.match(/-?\d+px/g).slice(0, 3).join(' '), $('#con-run').offsetHeight + 'px', $$('#s11 .tr').filter(e => e.getClientRects().length).length + ' 本', con.offsetHeight + 'px']; };
  const a = at('dark'), b = at('brand'); wear(skin);
  $('#cmp').innerHTML = ['枠線', '常に付く影', '実行ボタンの高さ', 'グラフの線', 'コンソール全体の高さ'].map((n, i) => `<tr><th scope="row">${n}</th><td>${a[i]}</td><td>${b[i]}</td></tr>`).join('');
}

/* 実寸トークン */
function live() {
  const w = innerWidth, cs = (s, p) => getComputedStyle($(s))[p], sh = cs('#maximalism .gn-insulate', 'boxShadow').match(/-?\d+(\.\d+)?px/g).slice(0, 3).join(' ');
  const rows = [['window.innerWidth', w + 'px'], ['現在のブレイクポイント', w <= 640 ? 'モバイル（640px 以下）' : w < 1024 ? 'タブレット（641〜1023px）' : 'デスクトップ（1024px 以上）'],
    ['H1 実寸', `${cs('h1', 'fontSize')} / ${cs('h1', 'lineHeight')}`], ['余白基準（節の上下 / 左右）', `${cs('#voice', 'paddingTop')} / ${cs('#voice .wrap', 'paddingLeft')}`],
    ['border-radius', cs('.gn-frame', 'borderTopLeftRadius')], ['枠線', cs('.gn-frame', 'borderTopWidth')], ['hard-shadow（shadow-lg）', sh]];
  $('#live').innerHTML = rows.map(([a, b]) => `<tr><th scope="row">${a}</th><td class="gn-num" style="text-align:left;white-space:normal">${b}</td></tr>`).join('');
}
let rz; addEventListener('resize', () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { render(); compare(); live(); }); });
render(); compare(); live(); document.fonts.ready.then(() => { render(); compare(); });

/* 6 状態の試作フォーム */
{
  const f = $('#demo'), i = $('#demo-f'), h = $('#demo-h'), out = $('#demo-out'), b = $('[type=submit]', f); let tm;
  const empty = () => { out.innerHTML = '<div class="gn-empty"><p class="body-1">まだ結果がありません</p><p class="small">周波数を入れて「計算する」を押してください。</p></div>'; };
  const ok = on => { i.setAttribute('aria-invalid', !on); h.className = on ? 'gn-hint' : 'gn-hint gn-hint-error'; h.textContent = on ? '1〜40 の数値を入れてください。' : '計算できません。1〜40 の数値に直してください。'; };
  const stop = () => { clearTimeout(tm); b.removeAttribute('aria-busy'); };
  f.addEventListener('submit', e => {
    e.preventDefault(); stop(); const v = Number(i.value), good = i.value.trim() !== '' && v >= 1 && v <= 40; ok(good);
    if (!good) { empty(); i.focus(); return; }
    b.setAttribute('aria-busy', 'true'); out.innerHTML = '<div class="sk" role="status" aria-label="計算中"><div class="gn-skeleton"></div><div class="gn-skeleton"></div><div class="gn-skeleton"></div></div>';
    tm = setTimeout(() => { stop(); out.innerHTML = `<div class="gn-kpi gn-kpi-yellow"><p class="gn-kpi-label">S11 @ ${v.toFixed(2)} GHz / SAMPLE DATA</p><p class="gn-kpi-value">−21.6 <small>dB</small></p></div>`; }, 900);
  });
  f.addEventListener('reset', () => { stop(); ok(true); empty(); });
  empty();
}

/* 万博ステージ */
{
  /* 吹き出しの重ね積み(brand.md §5-3 E)。[x%, y%, 大きさ, 色, しっぽ, 層, 文字] を後ろの層から順に置く。
     大きさ m/l/x、色 w=白 y=黄 k=墨(黄字) b=墨(水色字)、しっぽ dl/dr/ul/ur(下左・下右・上左・上右)。
     束にして重ね、束のあいだは L0 の水色を見せる(露出 35% 以上)。同じ語は 2 回まで。 */
  const C = { w: '', y: 'gn-bubble-yellow', k: 'gn-bubble-ink', b: 'gn-bubble-ink is-sky' }, Z = { m: '', l: 'gn-bubble-lg', x: 'is-xl' };
  /* 座標は 1148×640 で決め、いちばん近い角(または辺の中央)からの距離で置く。幅が変わっても束の重なりがほどけない */
  const near = (v, a) => v < 35 ? 0 : v > 65 ? 100 : a;
  const bubs = list => list.map(([x, y, s, c, t, z, w], i) => { const ax = near(x, 47), ay = near(y, 47), d = (v, a, n) => `calc(${a}% + ${((v - a) * n / 100).toFixed(0)}px*var(--k))`; return `<span class="gn-bubble${ax % 100 || ay % 100 ? ' is-far' : ''} ${Z[s]} ${C[c]}${t[1] === 'r' ? ' gn-bubble-tail-r' : ''}${t[0] === 'u' ? ' is-up' : ''}${i % 3 === 1 ? ' gn-bubble-tail-30' : ''}" style="left:${d(x, ax, 1148)};top:${d(y, ay, 640)};z-index:${z}">${w}</span>`; }).join('');
  const full = [
    [3, 5, 'm', 'k', 'dr', 1, 'REV.A'], [14, 7, 'l', 'w', 'dl', 1, 'S21 -1.1 dB'], [19, 15, 'l', 'b', 'dr', 2, '2.5D MoM'], [7, 14, 'x', 'y', 'dr', 3, '5.80 GHz'], [3, 22, 'l', 'w', 'ur', 2, 'FIG. 01'],
    [36, 6, 'l', 'y', 'dr', 2, 'GERBER READY'], [43, 12, 'l', 'k', 'dl', 3, 'DRC OK'],
    [82, 5, 'l', 'w', 'dl', 1, '28.0 GHz'], [95, 6, 'l', 'k', 'dr', 1, 'εr 3.66'], [75, 12, 'l', 'b', 'dr', 2, '3D FDTD'], [88, 14, 'x', 'y', 'dl', 3, 'S11 -28.4 dB'], [97, 22, 'l', 'w', 'ul', 2, 'PORT 1'],
    [4, 41, 'x', 'w', 'dr', 3, '50Ω LOCK'], [15, 47, 'l', 'k', 'ur', 2, 'BW 166 MHz'], [4, 48, 'l', 'y', 'dl', 1, 'λ/4'],
    [96, 43, 'x', 'k', 'dl', 3, '64×64 Cu'], [86, 49, 'l', 'w', 'ul', 2, 'tanδ 0.004'], [98, 53, 'l', 'y', 'dl', 1, '4.2 s'],
    [4, 77, 'l', 'b', 'ur', 1, 'Cu 18μm'], [11, 84, 'x', 'w', 'ur', 3, 'SIM = REAL.'], [4, 91.5, 'l', 'y', 'ur', 2, '2.45 GHz'], [20, 93, 'l', 'k', 'ul', 2, 'VIA 0.3 mm'],
    [37, 86, 'l', 'w', 'ul', 1, 'SMA'], [45, 92, 'x', 'y', 'ur', 3, '64×64 Cu'], [55, 88, 'l', 'k', 'ur', 2, 'REV.A'],
    [90, 78, 'l', 'w', 'ul', 1, '5.80 GHz'], [75, 88, 'l', 'y', 'ul', 1, 'PORT 2'], [84, 93, 'x', 'k', 'ur', 2, 'GERBER READY'], [95, 86, 'x', 'y', 'ul', 3, '50Ω LOCK'], [98, 95, 'm', 'w', 'ul', 3, 'FIG. 02']];
  /* 70%: 四隅に 4〜5 個ずつの束。あいだから方眼と銅箔を見せる */
  const part = [[3, 7, 'm', 'w', 'dl', 1, '5.80 GHz'], [23, 7.5, 'l', 'k', 'dl', 1, 'SIM = REAL.'], [13, 11.5, 'l', 'y', 'dr', 2, 'εr 3.66'], [33, 11.5, 'm', 'w', 'dr', 2, 'S11 -28.4 dB'], [6, 17, 'x', 'w', 'dr', 3, '64×64 Cu'],
    [97, 10, 'm', 'k', 'dr', 1, 'REV.A'], [76, 7.5, 'l', 'w', 'dl', 1, '50Ω LOCK'], [87, 11.5, 'l', 'b', 'dl', 2, '3D FDTD'], [94, 17, 'x', 'y', 'dl', 3, '28.0 GHz'],
    [4, 94, 'm', 'k', 'ur', 1, 'PORT 1'], [24, 94, 'l', 'w', 'ul', 1, 'FIG. 01'], [14, 91.5, 'l', 'b', 'ur', 2, '2.5D MoM'], [7, 84.5, 'x', 'y', 'ur', 3, 'GERBER READY'],
    [97, 94, 'm', 'w', 'ul', 1, 'DRC OK'], [77, 94, 'l', 'y', 'ur', 1, 'Cu 18μm'], [87, 89.5, 'l', 'k', 'ul', 2, 'BW 166 MHz'], [70.5, 90, 'm', 'w', 'ul', 2, 'SMA'], [93, 84.5, 'x', 'w', 'ul', 3, '2.45 GHz']];
  $('#sw95').innerHTML = bubs(full); $('#sw70').innerHTML = bubs(part);
  /* 16×16 銅箔は升目に丸ごと置き、切れ端を出さない */
  const svg = $('#st-cu'); let h = '', r = rng(91);
  const mot = s => { const q = rng(s), g = Array.from({ length: 16 }, () => new Uint8Array(16)); for (let y = 1; y < 15; y += 2) for (let x = 1; x < 9; x += 2) if (q() < .58) for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) { g[y + a][x + b] = 1; g[y + a][15 - x - b] = 1; } return cells(g); };
  for (let y = 80; y < 560; y += 80) for (let x = 40; x < 1120; x += 80) if (r() < .15) h += `<g transform="translate(${x} ${y})"><rect width="80" height="80" fill="${INK}"/><path transform="translate(8 8) scale(4)" fill="${YEL}" d="${mot(x * 7 + y)}"/></g>`;
  svg.innerHTML = h;
  const set = d => {
    $('#stage').dataset.d = d;
    const seen = id => $$(id + ' .gn-bubble').filter(e => e.offsetWidth).length, cu = getComputedStyle(svg).display !== 'none'; /* 狭い画面で省いた分は数えない */
    const on = { L0: true, L1: true, L2: d !== '25', L3: d !== '25' && cu, L4: true }, nm = { L0: d === '25' ? 'L0 白地' : 'L0 水色地', L1: d === '25' ? 'L1 ルーラーのみ' : 'L1 方眼', L2: d === '95' ? `L2 吹き出し ${seen('#sw95')} 個＋写真・帯` : `L2 吹き出し ${seen('#sw70')} 個`, L3: 'L3 銅箔', L4: 'L4 絶縁島' };
    $('#lv').innerHTML = Object.keys(on).map(k => `<span data-on="${on[k]}">${nm[k]} ${on[k] ? 'ON' : 'OFF'}</span>`).join('');
  };
  group($('#dens'), set); set('95');
  matchMedia('(max-width:640px)').addEventListener('change', () => set($('#stage').dataset.d));
}

/* アイコン一覧 */
$$('[data-ic]').forEach(el => group(el, v => {
  const t = $('#tiles'), k = el.dataset.ic;
  if (k === 'cat') $$('.tile', t).forEach(x => { x.hidden = v !== 'all' && x.dataset.cat !== v; });
  if (k === 'size') t.style.setProperty('--is', v + 'px');
  if (k === 'col') t.dataset.c = v;
}));
})();
