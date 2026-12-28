// Reads every active ad on MyCo's page in the Meta Ad Library.
// Run inside the open Ad Library tab, in three steps:
//   1. await mc.scroll()   repeat until it returns done: true
//   2. await mc.build()    groups copies of the same creative
//   3. mc.out(0), mc.out(1) ... until it returns "END"; save the lines as capture.txt
window.mc = (() => {
  const PAGE = '1355192194354054';
  const cards = () => (document.body.textContent.match(/Library ID: ?\d+/g) || []).length;
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const leaf = () => [...document.querySelectorAll('span,div')].filter(e => e.children.length === 0 && /^Library ID/.test(e.textContent));
  const up = fn => { const e = leaf()[0]; if (!e) return; let f = e[Object.keys(e).find(k => k.includes('Fiber'))]; while (f) { if (f.memoizedProps) fn(f.memoizedProps); f = f.return; } };
  const hasMore = () => { let m = null; up(p => { if (p && typeof p === 'object' && 'hasMoreResults' in p) m = p.hasMoreResults; }); return m; };
  async function scroll(ms = 40000) {
    const t = Date.now(); let same = 0, n = cards();
    while (Date.now() - t < ms && same < 12) { scrollTo(0, document.body.scrollHeight - 700); await wait(250); scrollTo(0, document.body.scrollHeight); await wait(700); const c = cards(); same = c === n ? same + 1 : 0; n = c; }
    const more = hasMore(); return { cards: n, more, done: more === false };
  }
  const img = u => new Promise(r => { if (!u) return r(null); const i = new Image(); i.crossOrigin = 'anonymous'; i.onload = () => r(i); i.onerror = () => r(null); i.src = u; setTimeout(() => r(null), 9000); });
  const hash = i => { const c = document.createElement('canvas'); c.width = 17; c.height = 16; const x = c.getContext('2d'); x.drawImage(i, 0, 0, 17, 16); const d = x.getImageData(0, 0, 17, 16).data; let h = ''; for (let y = 0; y < 16; y++) for (let z = 0; z < 16; z++) { const a = (y * 17 + z) * 4, b = a + 4; h += d[a] + d[a + 1] + d[a + 2] > d[b] + d[b + 1] + d[b + 2] ? 1 : 0; } return h.match(/.{4}/g).map(q => parseInt(q, 2).toString(16)).join(''); };
  const small = i => { const c = document.createElement('canvas'); c.width = 9; c.height = 8; const x = c.getContext('2d'); x.drawImage(i, 0, 0, 9, 8); const d = x.getImageData(0, 0, 9, 8).data; let h = ''; for (let y = 0; y < 8; y++) for (let z = 0; z < 8; z++) { const a = (y * 9 + z) * 4, b = a + 4; h += d[a] + d[a + 1] + d[a + 2] > d[b] + d[b + 1] + d[b + 2] ? 1 : 0; } return h.match(/.{4}/g).map(q => parseInt(q, 2).toString(16)).join(''); };
  const bits = h => [...h].map(c => parseInt(c, 16).toString(2).padStart(4, '0')).join('');
  const ham = (a, b) => { a = bits(a); b = bits(b); let n = 0; for (let i = 0; i < a.length; i++) n += a[i] !== b[i]; return n; };
  const med = a => { a = [...a].sort((x, y) => x - y); const m = a.length >> 1; return a.length ? (a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2) : ''; };
  const day = s => new Date(s * 1000).toISOString().slice(0, 10);
  let lines = [];
  async function build() {
    let env = null; up(p => { const v = p.value, c = v && (v.environment || v); if (c && typeof c.getStore === 'function') env = c; });
    const S = env.getStore().getSource();
    const val = (v, d = 0) => { if (v == null || typeof v !== 'object') return v; if (d > 5) return null; if (v.__ref) { const r = S.get(v.__ref); if (!r) return null; const o = {}; for (const k in r) if (!k.startsWith('__')) o[k] = val(r[k], d + 1); return o; } if (v.__refs) return v.__refs.map(x => val({ __ref: x }, d + 1)); if (Array.isArray(v)) return v.map(x => val(x, d + 1)); return v; };
    const order = [...new Set(leaf().map(e => e.textContent.match(/\d+/)[0]))]; const pos = new Map(order.map((x, i) => [x, i + 1]));
    const info = u => { try { const j = JSON.parse(atob(decodeURIComponent(new URL(u).searchParams.get('efg')).replace(/-/g, '+').replace(/_/g, '/'))); return [j.xpv_asset_id, j.duration_s]; } catch (e) { return [null, null]; } };
    const seen = {}; for (const i of S.getRecordIDs()) { const x = S.get(i); if (x && x.ad_archive_id && x.snapshot && String(x.page_id) === PAGE) seen[x.ad_archive_id] = x; }
    const ads = Object.entries(seen).map(([id, x]) => { const s = val(x.snapshot), v = (s.videos || [])[0] || (s.cards || []).find(c => c.video_hd_url || c.video_sd_url), im = (s.images || [])[0]; const [asset, dur] = v ? info(v.video_hd_url || v.video_sd_url || '') : [null, null]; const b = s.branded_content && s.branded_content.page_name; const imp = val(x.impressions_with_index); return { id, rank: pos.get(id) || 0, fmt: s.display_format, start: x.start_date, partner: !!b, creator: b ? [s.page_name, b].find(n => n && n !== 'MyCo') || '' : '', body: (s.body && s.body.text) || '', asset, dur, vurl: v && (v.video_sd_url || v.video_hd_url), thumb: v ? v.video_preview_image_url : im && (im.resized_image_url || im.original_image_url), low: !!imp && imp.impressions_index >= 0 }; });
    const todo = [], first = {}; for (const a of ads) { if (a.fmt === 'IMAGE') todo.push(a); else if (a.asset && !first[a.asset]) { first[a.asset] = a; todo.push(a); } }
    let q = [...todo], miss = 0; await Promise.all([...Array(12)].map(async () => { while (q.length) { const a = q.shift(), i = await img(a.thumb); if (!i) { miss++; continue; } a.hash = hash(i); a.fp = small(i); a.ratio = i.naturalWidth / i.naturalHeight; } }));
    const G = [], byAsset = {}; for (const a of ads) { let g; if (a.fmt === 'IMAGE') { if (!a.hash) continue; g = G.find(x => x.t === 'I' && ham(x.hash, a.hash) <= 14 && Math.abs(x.ratio - a.ratio) < .05); if (!g) G.push(g = { t: 'I', fp: a.fp, hash: a.hash, ratio: a.ratio, ads: [] }); } else if (a.fmt === 'VIDEO') { if (!a.asset) continue; g = byAsset[a.asset]; if (!g) { const h = first[a.asset]; G.push(g = byAsset[a.asset] = { t: 'V', fp: h.fp || '', hash: h.hash || '', ratio: h.ratio || 0, dur: a.dur, ads: [] }); } } else continue; g.ads.push(a); }
    G.forEach(g => { g.r = g.ads.filter(a => a.rank).sort((a, b) => a.rank - b.rank); g.best = g.r[0] ? g.r[0].rank : 999999; }); G.sort((a, b) => a.best - b.best); mc.groups = G;
    const c = f => ads.filter(f).length, t = f => [c(f), c(a => f(a) && a.rank), c(a => f(a) && a.rank && a.rank <= 100), c(a => f(a) && a.low)].join('/');
    lines = ['TOTAL|' + [ads.length, order.length, hasMore(), miss, t(a => a.fmt === 'VIDEO'), t(a => a.fmt === 'IMAGE'), t(a => a.fmt !== 'VIDEO' && a.fmt !== 'IMAGE'), t(a => a.fmt === 'VIDEO' && a.partner), t(a => a.fmt === 'VIDEO' && !a.partner)].join('|')];
    G.forEach((g, n) => { const r = g.r.map(a => a.rank), st = g.ads.map(a => a.start), cr = [...new Set(g.ads.map(a => a.creator.trim()).filter(Boolean))]; lines.push([g.t, n, g.fp, g.ratio.toFixed(3), g.dur || '', g.ads.length, r.length, r[0] || '', med(r), r.filter(x => x <= 100).length, g.ads.filter(a => a.low).length, day(Math.min(...st)), day(Math.max(...st)), new Set(st.map(day)).size, g.ads.filter(a => a.partner).length, cr.join(' & ').replace(/\|/g, '/'), (g.r[0] || g.ads[0]).id].join('|')); });
    return { lines: lines.length, total: lines[0] };
  }
  const out = p => lines.slice(p * 60, p * 60 + 60).join('\n') || 'END';
  // Contact sheet for new creatives: await mc.sheet([12, 40]) with group numbers from column 2, then take a screenshot
  async function sheet(ns) {
    document.getElementById('mcs')?.remove(); const o = document.createElement('div'); o.id = 'mcs'; o.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:2147483647;overflow:auto';
    const ev = (v, n, ms) => new Promise(r => { v.addEventListener(n, () => r(1), { once: true }); setTimeout(() => r(0), ms); });
    for (const n of ns) { const g = mc.groups[n], row = document.createElement('div'); row.style.cssText = 'display:flex;gap:2px;font:bold 12px Arial;color:#000;background:#ff0;margin-bottom:4px'; row.append('#' + n); const a = g.ads.find(x => g.t === 'I' ? x.thumb : x.vurl); if (g.t === 'I') { const i = document.createElement('img'); i.src = a.thumb; i.style.height = '360px'; row.append(i); } else { const v = document.createElement('video'); v.crossOrigin = 'anonymous'; v.muted = true; v.src = a.vurl; if (await ev(v, 'loadeddata', 15000)) for (const f of [.4, 1.5, 3, 5, .3 * v.duration, .5 * v.duration, .7 * v.duration, v.duration - .4]) { const p = ev(v, 'seeked', 8000); v.currentTime = f; await p; const k = document.createElement('canvas'); k.height = 230; k.width = Math.round(230 * v.videoWidth / v.videoHeight); k.getContext('2d').drawImage(v, 0, 0, k.width, k.height); row.append(k); } v.src = ''; } o.append(row); }
    document.body.append(o); await wait(800); return ns.map(n => ({ n, post: mc.groups[n].ads[0].body.slice(0, 160) }));
  }
  return { scroll, build, out, sheet, close: () => document.getElementById('mcs')?.remove() };
})(); 'ready'
