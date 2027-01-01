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
function topo(kind, seed, rough) {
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
  keep.forEach(k => f(...k));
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
const db = v => v.toFixed(1).replace('-', '−') + ' dB';
function s11(p, depth, f) { return -.5 - (depth - .5) * Math.max(...p.poles.map((o, i) => (p.poles.length > 1 && o ? .86 : 1) / (1 + ((f - p.f0 - o) / p.w) ** 2))); }
function render() {
  const p = P[c.f], s = S[c.s], t = +c.t, depth = t + s.over, peak = s11(p, depth, p.f0), fx = c.f === 'array' ? 1 : 2;
  const g = topo(c.f, p.seed + t, .12 + t / 100), fill = g.reduce((a, r) => a + r.reduce((x, y) => x + y, 0), 0) / 4096;
  $('#topo-p').setAttribute('d', cells(g));
  let m = ''; if (s.mesh) for (let i = s.mesh; i < 64; i += s.mesh) m += `M${i} 0V64M0 ${i}H64`;
  $('#topo-m').setAttribute('d', m); $('#topo-n').textContent = `Cu ${(fill * 100).toFixed(1)}%`;
  let lo = p.f0, hi = p.f0; const st = p.span / 2000;
  while (s11(p, depth, lo - st) <= -10) lo -= st; while (s11(p, depth, hi + st) <= -10) hi += st;

  const svg = $('#s11'), W = Math.max(260, svg.clientWidth), H = svg.clientHeight, L = 44, R = 16, T = 16, B = 32, F0 = p.f0 - p.span / 2;
  const X = f => L + (f - F0) / p.span * (W - L - R), Y = v => T + -v / 35 * (H - T - B);
  let d = '', hot = '';
  for (let i = 0; i <= 480; i++) { const f = F0 + p.span * i / 480, v = s11(p, depth, f), q = `${X(f).toFixed(1)} ${Y(v).toFixed(1)}`; d += (i ? 'L' : 'M') + q; if (v <= -10) hot += (hot ? 'L' : 'M') + q; }
  let o = '';
  for (let v = 0; v >= -30; v -= 10) o += `<path d="M${L} ${Y(v)}H${W - R}" stroke="#334155"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="12" fill="#fff">${v}</text>`;
  for (let i = 0; i <= 4; i++) { const f = F0 + p.span * i / 4; o += `<path d="M${X(f)} ${T}V${H - B}" stroke="#334155"/><text x="${X(f)}" y="${H - 10}" text-anchor="${i === 4 ? 'end' : 'middle'}" font-size="12" fill="#fff">${f.toFixed(fx)}</text>`; }
  const right = W - X(p.f0) - R > 130, tx = X(p.f0) + 16, ty = Math.min(Y(peak) + 4, H - B - 8);
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.innerHTML = o + `<path d="M${L} ${Y(-t)}H${W - R}" stroke="#fff" stroke-width="2" stroke-dasharray="6 6"/><text x="${L + 8}" y="${Y(-t) - 6}" font-size="12" fill="#fff">目標 −${t} dB</text>`
    + `<path d="${d}" fill="none" stroke="${SKY}" stroke-width="3"/><path d="${hot}" fill="none" stroke="${YEL}" stroke-width="5" stroke-linejoin="bevel"/><rect x="${X(p.f0) - 5}" y="${Y(peak) - 5}" width="10" height="10" fill="${YEL}" stroke="${INK}" stroke-width="2"/>`
    + (right ? `<text x="${tx}" y="${ty}" font-size="14" fill="${YEL}">${db(peak)}</text>` : '');
  $('#s11-n').textContent = `${p.f0.toFixed(2)} GHz / ${db(peak)}`;
  const spec = [['S11（中心周波数）', db(peak)], ['中心周波数', p.f0.toFixed(2) + ' GHz'], ['−10 dB 帯域', Math.round((hi - lo) * 1000) + ' MHz'], ['計算時間', s.time.toFixed(1) + ' s'], ['基板', 'εr 3.66'], ['外形', p.size]];
  $('#specs').innerHTML = spec.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  const k = x => `<span class="gn-tok-key">${x}</span>`, q = x => `<span class="gn-tok-str">${x}</span>`;
  $('#cli').innerHTML = `$ geneon solve --f0 ${q(p.f0.toFixed(2) + 'GHz')} --solver ${q(s.flag)} --s11 ${q('-' + t + 'dB')}\n${k('[grid]')}  64×64 binary / εr 3.66 / Cu 18μm\n${k('[solve]')} ${s.label} / ${s.iter} iter / ${s.time.toFixed(1)} s\n${k('[check]')} S11 ${db(peak)} @ ${p.f0.toFixed(2)} GHz → PASS\n${k('[out]')}   ${p.name}_s${t}.gbr → GERBER READY\n<span class="gn-tok-dim"># SAMPLE DATA: 表示用の見本で、実測値ではありません</span>`;
}
$$('[data-cfg]').forEach(el => group(el, v => { c[el.dataset.cfg] = v; render(); }));

/* 実寸トークン */
function live() {
  const w = innerWidth, cs = (s, p) => getComputedStyle($(s))[p], sh = cs('#maximalism .gn-insulate', 'boxShadow').match(/-?\d+(\.\d+)?px/g).slice(0, 3).join(' ');
  const rows = [['window.innerWidth', w + 'px'], ['現在のブレイクポイント', w <= 640 ? 'モバイル（640px 以下）' : w < 1024 ? 'タブレット（641〜1023px）' : 'デスクトップ（1024px 以上）'],
    ['H1 実寸', `${cs('h1', 'fontSize')} / ${cs('h1', 'lineHeight')}`], ['余白基準（節の上下 / 左右）', `${cs('#voice', 'paddingTop')} / ${cs('#voice .wrap', 'paddingLeft')}`],
    ['border-radius', cs('.gn-frame', 'borderTopLeftRadius')], ['枠線', cs('.gn-frame', 'borderTopWidth')], ['hard-shadow（shadow-lg）', sh]];
  $('#live').innerHTML = rows.map(([a, b]) => `<tr><th scope="row">${a}</th><td class="gn-num" style="text-align:left;white-space:normal">${b}</td></tr>`).join('');
}
let rz; addEventListener('resize', () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { render(); live(); }); });
render(); live();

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
  /* 吹き出しの重ね積み(brand.md §5-3 E)。[x%, y%, 大きさ, 色, しっぽ, 層] を後ろの層から順に置く。
     大きさ s/m/l/x、色 w=白 y=黄 k=墨(黄字) b=墨(水色字)、しっぽ dl/dr/ul/ur(下左・下右・上左・上右) */
  const words = ['5.80 GHz', 'S11 -28.4 dB', '50Ω LOCK', 'SIM = REAL.', '64×64 Cu', 'GERBER READY', 'εr 3.66', 'REV.A'];
  const C = { w: '', y: 'gn-bubble-yellow', k: 'gn-bubble-ink', b: 'gn-bubble-ink is-sky' }, Z = { s: 'gn-bubble-sm', m: '', l: 'gn-bubble-lg', x: 'is-xl' };
  const bubs = list => list.map(([x, y, s, c, t, z], i) => `<span class="gn-bubble ${Z[s]} ${C[c]}${t[1] === 'r' ? ' gn-bubble-tail-r' : ''}${t[0] === 'u' ? ' is-up' : ''}${i % 3 === 1 ? ' gn-bubble-tail-30' : ''}" style="left:${x}%;top:${y}%;z-index:${z}">${words[(i * 3 + (i >> 3)) % 8]}</span>`).join('');
  const T = ['dl', 'ur', 'dr', 'ul'];
  /* 95%: 後ろ 2 層を段違いで一面に敷く(白→黄→墨を斜めに回して同色の隣り合いを避ける) */
  const full = [];
  for (let r = 0; r < 13; r++) for (let q = 0; q < 8; q++) {
    const x = q * 13.5 + (r % 2 ? 7 : 1) + (r * 7 + q * 3) % 5 - 2, y = r * 7.4 + 3 + (q * 3 + r * 2) % 5 - 2;
    if (x > 28 && x < 72 && y > 28 && y < 74) continue; /* 主役カードの真裏は省く */
    full.push([x, y, 'llm'[(q + r) % 3], 'wykwyb'[(q + r * 2) % 6], T[(q + r * 3) % 4], 1 + (q + r) % 2]);
  }
  /* 手前 2 層: 大型を主役の四方へ。一部はカードの裏へ潜り込ませる */
  full.push([8, 3.5, 'l', 'b', 'dl', 1], [73, 4, 'l', 'w', 'dl', 2], [11, 15, 'x', 'y', 'dr', 4], [38, 9, 'x', 'w', 'dl', 3], [63, 16, 'x', 'k', 'dr', 3], [89, 12, 'x', 'w', 'dl', 4], [8, 42, 'x', 'w', 'ur', 3], [19, 57, 'x', 'k', 'dl', 4],
    [93, 38, 'x', 'y', 'ul', 3], [82, 53, 'x', 'w', 'dr', 4], [10, 80, 'x', 'y', 'ur', 4], [33, 89, 'x', 'w', 'ul', 3], [57, 84, 'x', 'y', 'dr', 4], [74, 93, 'x', 'b', 'ul', 3], [91, 77, 'x', 'y', 'ul', 4]);
  /* 70%: 四隅に 4〜5 個ずつの束。あいだから方眼と銅箔を見せる */
  const part = [[3, 7, 'm', 'w', 'dl', 1], [23, 7.5, 'l', 'k', 'dl', 1], [13, 11.5, 'l', 'y', 'dr', 2], [33, 11.5, 'm', 'w', 'dr', 2], [6, 17, 'x', 'w', 'dr', 3],
    [97, 7, 'm', 'k', 'dr', 1], [76, 7.5, 'l', 'w', 'dl', 1], [87, 11.5, 'l', 'b', 'dl', 2], [94, 17, 'x', 'y', 'dl', 3],
    [4, 94, 'm', 'k', 'ur', 1], [24, 94, 'l', 'w', 'ul', 1], [13, 89.5, 'l', 'b', 'ur', 2], [7, 84.5, 'x', 'y', 'ur', 3],
    [97, 94, 'm', 'w', 'ul', 1], [77, 94, 'l', 'y', 'ur', 1], [87, 89.5, 'l', 'k', 'ul', 2], [67, 90, 'm', 'w', 'ul', 2], [93, 84.5, 'x', 'w', 'ul', 3]];
  $('#sw95').innerHTML = bubs(full); $('#sw70').innerHTML = bubs(part);
  /* 16×16 銅箔は升目に丸ごと置き、切れ端を出さない */
  const svg = $('#st-cu'); let h = '', r = rng(91);
  const mot = s => { const q = rng(s), g = Array.from({ length: 16 }, () => new Uint8Array(16)); for (let y = 1; y < 15; y += 2) for (let x = 1; x < 9; x += 2) if (q() < .58) for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) { g[y + a][x + b] = 1; g[y + a][15 - x - b] = 1; } return cells(g); };
  for (let y = 80; y < 560; y += 80) for (let x = 40; x < 1120; x += 80) if (r() < .6) h += `<g transform="translate(${x} ${y})"><rect width="80" height="80" fill="${INK}"/><path transform="translate(8 8) scale(4)" fill="${YEL}" d="${mot(x * 7 + y)}"/></g>`;
  svg.innerHTML = h;
  const set = d => {
    $('#stage').dataset.d = d;
    const on = { L0: true, L1: true, L2: d !== '25', L3: d !== '25', L4: true }, nm = { L0: d === '25' ? 'L0 白地' : 'L0 水色地', L1: d === '25' ? 'L1 ルーラーのみ' : 'L1 方眼', L2: d === '95' ? `L2 吹き出し ${full.length} 個＋写真・帯` : `L2 吹き出し ${part.length} 個`, L3: 'L3 銅箔', L4: 'L4 絶縁島' };
    $('#lv').innerHTML = Object.keys(on).map(k => `<span data-on="${on[k]}">${nm[k]} ${on[k] ? 'ON' : 'OFF'}</span>`).join('');
  };
  group($('#dens'), set); set('95');
}

/* アイコン一覧 */
$$('[data-ic]').forEach(el => group(el, v => {
  const t = $('#tiles'), k = el.dataset.ic;
  if (k === 'cat') $$('.tile', t).forEach(x => { x.hidden = v !== 'all' && x.dataset.cat !== v; });
  if (k === 'size') t.style.setProperty('--is', v + 'px');
  if (k === 'col') t.dataset.c = v;
}));
})();
