/* =========================================================================
   首頁產業地圖（index.html「16 檔產業地圖」區塊）
   - 16 檔照證交所／櫃買中心登記的總部住址插在台灣地圖上
   - 點一家公司：上游供應商（藍線，流向該公司）與下游客戶（橘線，從該公司流出）全部連出來
   - 台灣的上下游公司在地圖上標點；海外公司不標點，線拉到地圖邊緣的地區標籤
   - 上下游關係「不在這支檔案裡」，而是即時讀 sector_stocks.json 各檔的 treeChain，
     和個股彈窗的樹狀圖是同一份資料，不會兩邊講不一樣的話。
   - data/supply_map.json 只負責：treeChain 名稱 → 實體（aliases）、實體 → 點位（entities）。
     對不到 alias 的名稱一律當「類別」列在側欄、不畫線，不會被猜成某家公司。
   依賴：Leaflet 1.9.4（底圖、縮放），其餘自己畫在一層 SVG 疊圖上。
   ========================================================================= */
(function () {
  'use strict';

  const SVGNS = 'http://www.w3.org/2000/svg';
  const UP = '#0369a1';     // 上游供應商（藍）
  const DOWN = '#c2410c';   // 下游客戶（橘）
  const BOTH = '#7c3aed';   // 同時是供應商也是客戶

  const GROUPS = {
    odm:         { c: '#1e40af', n: 'AI 伺服器代工' },
    components:  { c: '#b45309', n: '零組件與散熱' },
    ipc_iot:     { c: '#4338ca', n: '工業電腦 IoT' },
    brand_pc:    { c: '#be185d', n: '電腦品牌' },
    peripherals: { c: '#0f766e', n: '週邊與顯示' }
  };
  const GROUP_ORDER = ['odm', 'components', 'brand_pc', 'ipc_iot', 'peripherals'];

  // 海外地區標籤放在地圖左右兩側中段：台灣東邊（太平洋，美日韓）與西邊（台灣海峽，中國、歐洲）。
  // 不放上緣：北部公司密集，窄螢幕時北端剛好在右上角，標籤會壓住名牌（375px 實測過）
  const REGION_GROUP = { '美國': '美國', '日本': '日本', '韓國': '韓國', '中國': '中國', '英國': '歐洲', '德國': '歐洲', '瑞士': '歐洲' };
  const REGION_ANCHOR = {
    '日本': { side: 'right', t: 0.34 },
    '韓國': { side: 'right', t: 0.44 },
    '美國': { side: 'right', t: 0.54 },
    '中國': { side: 'left',  t: 0.34 },
    '歐洲': { side: 'left',  t: 0.48 }
  };

  // 方位參考用的城市名（市中心附近，只是讓人認得出地圖在哪，不是資料點）
  const CITIES = [
    ['台北', 25.047, 121.517], ['桃園', 24.993, 121.301], ['新竹', 24.804, 120.968], ['台中', 24.147, 120.674],
    ['嘉義', 23.480, 120.449], ['台南', 22.999, 120.227], ['高雄', 22.627, 120.301], ['花蓮', 23.977, 121.604], ['宜蘭', 24.757, 121.753]
  ];

  const state = {
    stocks: [], byId: {}, ents: {}, rel: {}, map: null, svg: null, gEdges: null, gNodes: null,
    stage: null, badgeLayer: null, tip: null, panel: null, chipsBox: null,
    selected: null, nodes: new Map(), edges: [], badges: new Map(), hoverKey: null,
    openModal: null, raf: 0, reduceMotion: false
  };

  /* ---------- 1. 從 treeChain 建上下游關係（16 檔之間雙向補齊） ---------- */
  function buildRelations(stocks, data) {
    const alias = data.aliases || {};
    const ents = data.entities || {};
    const rel = {};
    stocks.forEach(s => { rel[s.id] = { up: new Map(), down: new Map(), upCat: [], downCat: [] }; });

    function put(m, id, info) {
      const cur = m.get(id);
      // 自己清單裡寫的（direct）優先於從對方清單反推的（via）
      if (!cur || (cur.via && !info.via)) m.set(id, info);
    }
    function add(sid, dir, leaf) {
      const ids = alias[leaf.name];
      if (!ids) { rel[sid][dir + 'Cat'].push({ name: leaf.name, role: leaf.role || '' }); return; }
      ids.forEach(id => {
        if (id === sid || !ents[id]) return;
        put(rel[sid][dir], id, { role: leaf.role || '', leaf: leaf.name, via: null });
        if (rel[id]) {
          // 對方也是 16 檔之一：反向補一條，讓點對方時也看得到這段關係
          const rdir = dir === 'up' ? 'down' : 'up';
          put(rel[id][rdir], sid, { role: '', leaf: leaf.name, via: sid });
        }
      });
    }
    stocks.forEach(s => {
      const tc = s.treeChain || {};
      (tc.upstreamLeaves || []).forEach(l => add(s.id, 'up', l));
      (tc.downstreamLeaves || []).forEach(l => add(s.id, 'down', l));
    });
    return rel;
  }

  /* ---------- 2. 小工具 ---------- */
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  function el(tag, attrs, parent) {
    const n = document.createElementNS(SVGNS, tag);
    if (attrs) for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function entLabel(id) {
    const e = state.ents[id];
    if (!e) return id;
    if (e.kind === 'tw16' || e.kind === 'tw') return e.name;
    return e.name;
  }
  function entSub(id) {
    const e = state.ents[id];
    if (!e) return '';
    if (e.code) return e.code;
    return e.en && e.en !== e.name ? e.en : '';
  }
  function relationColor(info) { return info.up && info.down ? BOTH : (info.up ? UP : DOWN); }

  /* ---------- 3. 選取狀態下：哪些點要出現、哪些線要畫 ---------- */
  function currentView() {
    const sel = state.selected;
    const view = { connected: new Map(), overseas: new Map(), lines: [] };
    if (!sel) return view;
    const r = state.rel[sel];
    const mark = (id, dir, info) => {
      const e = state.ents[id];
      if (!e) return;
      if (e.kind === 'overseas') {
        const g = REGION_GROUP[e.region] || '美國';
        if (!view.overseas.has(g)) view.overseas.set(g, { up: [], down: [] });
        view.overseas.get(g)[dir].push(id);
        view.lines.push({ key: dir + ':' + id, dir, id, region: g });
      } else if (e.kind === 'tw' || e.kind === 'tw16') {
        const c = view.connected.get(id) || { up: false, down: false };
        c[dir] = true;
        view.connected.set(id, c);
        view.lines.push({ key: dir + ':' + id, dir, id });
      }
    };
    r.up.forEach((info, id) => mark(id, 'up', info));
    r.down.forEach((info, id) => mark(id, 'down', info));
    return view;
  }

  /* ---------- 4. 建立 DOM（選取改變時才重建；平移縮放只更新座標） ---------- */
  function rebuild() {
    const view = currentView();
    state.view = view;
    state.gEdges.textContent = '';
    state.gNodes.textContent = '';
    state.badgeLayer.textContent = '';
    state.nodes.clear();
    state.edges = [];
    state.badges.clear();

    // 節點：16 檔永遠在；台灣的上下游公司只在被連到時出現
    const ids = state.stocks.map(s => s.id);
    view.connected.forEach((_, id) => { if (!ids.includes(id)) ids.push(id); });

    ids.forEach(id => {
      const e = state.ents[id];
      if (!e || e.lat == null) return;
      const isSel = id === state.selected;
      const conn = view.connected.get(id);
      const is16 = e.kind === 'tw16';
      const stock = state.byId[id];
      const g = el('g', { class: 'smap-node' + (is16 ? ' is16' : ' isTw') + (isSel ? ' sel' : '') + (conn ? ' conn' : '') + (state.selected && !isSel && !conn ? ' dim' : ''), tabindex: is16 ? '0' : '-1', role: is16 ? 'button' : 'img' }, state.gNodes);
      g.setAttribute('aria-label', is16 ? `${e.name} ${id}，點選顯示上下游` : `${e.name} ${id}`);
      const color = is16 ? (GROUPS[stock && stock.subGroup] || GROUPS.odm).c : '#ffffff';
      if (isSel) el('circle', { class: 'smap-pulse', r: 10, fill: 'none', stroke: color }, g);
      el('circle', { class: 'smap-hit', r: 15, fill: 'transparent' }, g);
      const rr = isSel ? 9 : is16 ? ((stock && stock.isLeader) ? 7 : 6) : 4.5;
      const ring = conn ? relationColor(conn) : '#ffffff';
      el('circle', { class: 'smap-dot', r: rr, fill: color, stroke: is16 ? ring : relationColor(conn || { up: true }), 'stroke-width': conn ? 2.6 : 2 }, g);
      const leader = el('line', { class: 'smap-leader', x1: 0, y1: 0, x2: 0, y2: 0 }, g);
      const label = el('text', { class: 'smap-label' + (is16 ? '' : ' small'), 'text-anchor': 'start', 'dominant-baseline': 'middle' }, g);
      label.textContent = e.name;
      const node = { id, e, g, label, leader, r: rr, is16, isSel, conn, w: 0, h: isSel ? 21 : is16 ? 18 : 16, x: 0, y: 0 };
      state.nodes.set(id, node);

      g.addEventListener('mouseenter', ev => showTip(id, ev));
      g.addEventListener('mousemove', ev => moveTip(ev));
      g.addEventListener('mouseleave', hideTip);
      if (is16) {
        g.addEventListener('click', ev => { ev.stopPropagation(); select(id === state.selected ? null : id, true); });
        g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); select(id === state.selected ? null : id, true); } });
      }
    });
    state.nodes.forEach(n => { try { n.w = n.label.getComputedTextLength() + 4; } catch (_) { n.w = n.e.name.length * 14; } });

    // 線：每條兩層（底層畫出動畫 + 上層流動虛線）
    view.lines.forEach((ln, i) => {
      const color = ln.dir === 'up' ? UP : DOWN;
      const g = el('g', { class: 'smap-edge ' + ln.dir, 'data-key': ln.key }, state.gEdges);
      const under = el('path', { class: 'smap-edge-under', stroke: color }, g);
      const flow = el('path', { class: 'smap-edge-flow' }, g);
      state.edges.push(Object.assign({ g, under, flow, i }, ln));
    });

    // 海外地區標籤
    view.overseas.forEach((v, region) => {
      const b = document.createElement('div');
      b.className = 'smap-badge';
      const names = [...v.up, ...v.down].map(id => state.ents[id].name);
      b.innerHTML = `<span class="smap-badge-region">${esc(region)}</span>` +
        (v.up.length ? `<span class="smap-badge-n up">供 ${v.up.length}</span>` : '') +
        (v.down.length ? `<span class="smap-badge-n down">客 ${v.down.length}</span>` : '');
      b.title = `${region}：${names.join('、')}`;
      state.badgeLayer.appendChild(b);
      state.badges.set(region, { el: b, w: 0, h: 0, x: 0, y: 0 });
    });

    layout();
    drawIn();
  }

  // 描線動畫：依每條線的實際長度設虛線再收回（pathLength + CSS 虛線在 Chrome 會變成 1px 點線，不能用）
  function drawIn() {
    if (state.reduceMotion) return;
    state.edges.forEach((ed, i) => {
      const p = ed.under;
      let len = 0;
      try { len = p.getTotalLength(); } catch (_) { return; }
      if (!len) return;
      const delay = Math.min(i * 45, 650);
      p.style.transition = 'none';
      p.style.strokeDasharray = len + ' ' + len;
      p.style.strokeDashoffset = len;
      ed.flow.style.opacity = '0';
      p.getBoundingClientRect();
      p.style.transition = `stroke-dashoffset .7s ease-out ${delay}ms`;
      p.style.strokeDashoffset = '0';
      setTimeout(() => {
        p.style.transition = ''; p.style.strokeDasharray = ''; p.style.strokeDashoffset = '';
        ed.flow.style.opacity = '';
      }, delay + 750);
    });
  }

  /* ---------- 5. 依目前地圖視角排版（平移、縮放、改尺寸時呼叫） ---------- */
  function layout() {
    if (!state.map) return;
    const size = state.map.getSize();
    const W = size.x, H = size.y;
    state.svg.setAttribute('width', W);
    state.svg.setAttribute('height', H);

    // 5-1 點位：同一條路上的公司（例如研華與致伸都在內湖瑞光路）會疊在一起，散開一點
    const pts = [];
    state.nodes.forEach(n => {
      const p = state.map.latLngToContainerPoint([n.e.lat, n.e.lng]);
      n.tx = p.x; n.ty = p.y; n.x = p.x; n.y = p.y;
      pts.push(n);
    });
    const seen = new Set();
    pts.forEach(a => {
      if (seen.has(a.id)) return;
      const grp = pts.filter(b => !seen.has(b.id) && Math.hypot(a.tx - b.tx, a.ty - b.ty) < 13);
      if (grp.length > 1) {
        const cx = grp.reduce((s, b) => s + b.tx, 0) / grp.length;
        const cy = grp.reduce((s, b) => s + b.ty, 0) / grp.length;
        const rad = 8 + grp.length * 2;
        grp.sort((p, q) => p.id.localeCompare(q.id)).forEach((b, k) => {
          const ang = -Math.PI / 2 + k * 2 * Math.PI / grp.length;
          b.x = cx + rad * Math.cos(ang); b.y = cy + rad * Math.sin(ang);
        });
      }
      grp.forEach(b => seen.add(b.id));
    });

    // 5-3 海外標籤位置（貼地圖邊緣，同一側的不互相壓到）
    const used = { left: [], right: [], top: [] };
    state.badges.forEach((b, region) => {
      const a = REGION_ANCHOR[region] || REGION_ANCHOR['美國'];
      b.w = b.el.offsetWidth; b.h = b.el.offsetHeight;
      let x, y;
      if (a.side === 'right') { x = W - b.w - 10; y = a.t * H; }
      else if (a.side === 'left') { x = 10; y = a.t * H; }
      else { x = a.t * W - b.w / 2; y = 10; }
      x = Math.max(8, Math.min(W - b.w - 8, x));
      y = Math.max(8, Math.min(H - b.h - 24, y));
      // 與同側既有標籤錯開
      const lane = used[a.side];
      while (lane.some(o => Math.abs(o.x - x) < b.w && Math.abs(o.y - y) < b.h + 4)) {
        if (a.side === 'top') x -= b.w + 6; else y += b.h + 6;
      }
      lane.push({ x, y });
      b.x = x; b.y = y;
      b.el.style.transform = `translate(${x.toFixed(0)}px,${y.toFixed(0)}px)`;
      b.side = a.side;
    });

    // 5-2 名牌：重要的先放；地區標籤先佔位，名牌避開它。
    //     近處八個方位都被占走就往外推一圈並拉細引線；還是放不下：被選的那家照放，其餘藏起來（清單裡仍看得到）
    const placed = [];
    state.nodes.forEach(n => placed.push({ x: n.x - n.r - 1, y: n.y - n.r - 1, w: 2 * n.r + 2, h: 2 * n.r + 2 }));
    state.badges.forEach(b => placed.push({ x: b.x - 2, y: b.y - 2, w: b.w + 4, h: b.h + 4 }));
    const hit = b => placed.some(p => b.x < p.x + p.w && b.x + b.w > p.x && b.y < p.y + p.h && b.y + b.h > p.y);
    // 沒選任何公司時，族群龍頭的名牌優先（北部太密，總覽時一般成員的名牌可能讓位）
    const prio = n => n.isSel ? 0 : n.conn && n.is16 ? 1 : n.conn ? 2 : (!state.selected && state.byId[n.id] && state.byId[n.id].isLeader) ? 2 : 3;
    const order = [...state.nodes.values()].sort((a, b) => prio(a) - prio(b));
    const DIRS = [[1, 0, 'start'], [-1, 0, 'end'], [0, -1, 'middle'], [0, 1, 'middle'], [0.8, -0.8, 'start'], [-0.8, -0.8, 'end'], [0.8, 0.8, 'start'], [-0.8, 0.8, 'end']];
    order.forEach(n => {
      let pick = null;
      const rings = prio(n) <= 2 ? [0, 14, 28] : [0];
      for (const extra of rings) {
        for (const [ux, uy, anchor] of DIRS) {
          const gap = n.r + 4 + extra;
          const dx = ux * gap, dy = uy * (gap + (ux === 0 ? n.h / 2 : n.h / 2 - 2));
          const bx = anchor === 'start' ? n.x + dx : anchor === 'end' ? n.x + dx - n.w : n.x + dx - n.w / 2;
          const box = { x: bx, y: n.y + dy - n.h / 2, w: n.w, h: n.h };
          if (box.x < 2 || box.x + box.w > W - 2 || box.y < 2 || box.y + box.h > H - 18) continue;
          if (!hit(box)) { pick = { dx, dy, anchor, box, extra }; break; }
        }
        if (pick) break;
      }
      if (!pick && prio(n) === 0) pick = { dx: n.r + 4, dy: 0, anchor: 'start', box: { x: n.x + n.r + 4, y: n.y - n.h / 2, w: n.w, h: n.h }, extra: 0 };
      if (pick) {
        placed.push(pick.box);
        n.label.setAttribute('x', pick.dx.toFixed(1));
        n.label.setAttribute('y', pick.dy.toFixed(1));
        n.label.setAttribute('text-anchor', pick.anchor);
        n.label.style.display = '';
        if (pick.extra) {
          const len = Math.hypot(pick.dx, pick.dy) || 1;
          const k = (len - 3) / len;
          n.leader.setAttribute('x2', (pick.dx * k).toFixed(1)); n.leader.setAttribute('y2', (pick.dy * k).toFixed(1));
          n.leader.style.display = '';
        } else n.leader.style.display = 'none';
      } else {
        n.label.style.display = 'none';
        n.leader.style.display = 'none';
      }
      n.g.setAttribute('transform', `translate(${n.x.toFixed(1)},${n.y.toFixed(1)})`);
    });

    // 5-2b 城市名：只在不壓到公司點與名牌時才畫（北部公司密集時，城市名讓位）
    CITIES.forEach(c => {
      if (!c.el) return;
      const p = state.map.latLngToContainerPoint([c[1], c[2]]);
      c.el.setAttribute('x', p.x.toFixed(1)); c.el.setAttribute('y', (p.y + 4).toFixed(1));
      const box = { x: p.x - 18, y: p.y - 8, w: 36, h: 16 };
      const off = box.x < 0 || box.x + box.w > W || box.y < 0 || box.y + box.h > H;
      c.el.style.display = off || hit(box) ? 'none' : '';
    });

    // 5-4 連線
    const sel = state.nodes.get(state.selected);
    state.edges.forEach((ed, k) => {
      if (!sel) return;
      let ax, ay, bx, by;
      if (ed.region) {
        const b = state.badges.get(ed.region);
        if (!b) return;
        // 同一個地區有供也有客：供應線接標籤上半、客戶線接下半
        const off = ed.dir === 'up' ? -0.22 : 0.22;
        const px = b.side === 'right' ? b.x : b.side === 'left' ? b.x + b.w : b.x + b.w / 2 + off * b.w;
        const py = b.side === 'top' ? b.y + b.h : b.y + b.h / 2 + off * b.h;
        if (ed.dir === 'up') { ax = px; ay = py; bx = sel.x; by = sel.y; } else { ax = sel.x; ay = sel.y; bx = px; by = py; }
      } else {
        const o = state.nodes.get(ed.id);
        if (!o) return;
        if (ed.dir === 'up') { ax = o.x; ay = o.y; bx = sel.x; by = sel.y; } else { ax = sel.x; ay = sel.y; bx = o.x; by = o.y; }
      }
      const mx = (ax + bx) / 2, my = (ay + by) / 2;
      const dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy) || 1;
      // 弧度：供應線往一邊彎、客戶線往另一邊彎，同一對公司互為上下游時兩條線才分得開
      const bend = (ed.dir === 'up' ? 1 : -1) * Math.min(0.22 * len, 90);
      const cx = mx + (-dy / len) * bend, cy = my + (dx / len) * bend;
      const d = `M${ax.toFixed(1)},${ay.toFixed(1)} Q${cx.toFixed(1)},${cy.toFixed(1)} ${bx.toFixed(1)},${by.toFixed(1)}`;
      ed.under.setAttribute('d', d);
      ed.flow.setAttribute('d', d);
    });
  }

  function scheduleLayout() {
    if (state.raf) return;
    state.raf = requestAnimationFrame(() => { state.raf = 0; layout(); });
  }

  /* ---------- 6. 側欄 ---------- */
  function renderChips() {
    const box = state.chipsBox;
    box.innerHTML = GROUP_ORDER.map(g => {
      const list = state.stocks.filter(s => s.subGroup === g);
      if (!list.length) return '';
      return `<div class="smap-chip-row"><span class="smap-chip-group" style="--gc:${GROUPS[g].c}">${GROUPS[g].n}</span><div class="smap-chip-list">` +
        list.map(s => `<button type="button" class="smap-chip${s.id === state.selected ? ' on' : ''}" data-id="${s.id}" aria-pressed="${s.id === state.selected}" style="--gc:${GROUPS[g].c}">${s.isLeader ? '👑 ' : ''}${esc(s.name)}</button>`).join('') +
        `</div></div>`;
    }).join('');
    box.querySelectorAll('.smap-chip').forEach(b => b.addEventListener('click', () => {
      const id = b.dataset.id;
      select(id === state.selected ? null : id, true);
    }));
  }

  function relItems(map, cats, dir) {
    const rows = [];
    const order = { tw16: 0, tw: 1, 'tw-unlisted': 2, overseas: 3 };
    const list = [...map.entries()].sort((a, b) => (order[state.ents[a[0]].kind] - order[state.ents[b[0]].kind]));
    list.forEach(([id, info]) => {
      const e = state.ents[id];
      const where = e.kind === 'overseas' ? `海外 · ${esc(e.region)}` : e.kind === 'tw-unlisted' ? '台灣 · 未上市（未標點）' : `${e.market} · ${esc((e.address || '').replace(/^\(\d+\)/, '').slice(0, 6))}`;
      const via = info.via ? `<span class="smap-via">依${esc(state.byId[info.via] ? state.byId[info.via].name : info.via)}的${dir === 'up' ? '客戶' : '供應商'}清單</span>` : '';
      const role = info.role ? `<span class="smap-role">${esc(info.role)}</span>` : '';
      const leafNote = (info.leaf && /等|\//.test(info.leaf)) ? `<span class="smap-via">原文：${esc(info.leaf)}</span>` : '';
      const clickable = e.kind === 'tw16';
      rows.push(`<li class="smap-item ${dir}${clickable ? ' link' : ''}" data-key="${dir}:${id}" ${clickable ? `data-go="${id}" tabindex="0" role="button"` : ''}>
        <span class="smap-item-dot"></span>
        <span class="smap-item-main"><span class="smap-item-name">${esc(entLabel(id))}${entSub(id) ? `<small>${esc(entSub(id))}</small>` : ''}</span>${role}${via}${leafNote}</span>
        <span class="smap-item-where">${where}</span></li>`);
    });
    cats.forEach(c => rows.push(`<li class="smap-item cat"><span class="smap-item-dot"></span><span class="smap-item-main"><span class="smap-item-name">${esc(c.name)}</span>${c.role ? `<span class="smap-role">${esc(c.role)}</span>` : ''}</span><span class="smap-item-where">類別</span></li>`));
    return rows.join('');
  }

  function renderPanel() {
    const p = state.panel;
    const id = state.selected;
    if (!id) {
      p.innerHTML = `<div class="smap-empty">
        <div class="smap-empty-title">👆 點地圖上任一家公司</div>
        <p>或點上方的公司名稱。藍線是<b class="t-up">上游供應商</b>（流向這家公司），橘線是<b class="t-down">下游客戶</b>（從這家公司流出）。台灣的上下游公司會在地圖上標出來，海外公司則把線拉到地圖邊緣的地區標籤。</p>
        <p class="smap-empty-hint">北部公司很密集，可以先按左上角「北台灣」放大。</p></div>`;
      return;
    }
    const s = state.byId[id], e = state.ents[id], r = state.rel[id];
    const cnt = (m, cats) => {
      let tw = 0, ov = 0;
      m.forEach((_, k) => { state.ents[k].kind === 'overseas' ? ov++ : tw++; });
      return { n: m.size, tw, ov, cat: cats.length };
    };
    const cu = cnt(r.up, r.upCat), cd = cnt(r.down, r.downCat);
    const g = GROUPS[s.subGroup] || GROUPS.odm;
    const sub = c => [c.tw ? `台灣 ${c.tw}` : '', c.ov ? `海外 ${c.ov}` : ''].filter(Boolean).join(' · ') + (c.cat ? `${c.n ? '，' : ''}另 ${c.cat} 項類別` : '');
    p.innerHTML = `
      <div class="smap-sel-head">
        <span class="smap-sel-tag" style="--gc:${g.c}">${g.n}</span>
        <div class="smap-sel-name">${esc(s.name)} <span>${id}</span>${s.isLeader ? ' <em>👑 族群龍頭</em>' : ''}</div>
        <div class="smap-sel-addr">總部：${esc((e.address || '').replace(/^\(\d+\)/, ''))}（${e.market}）</div>
      </div>
      <div class="smap-counts">
        <div class="smap-count up"><div class="lbl">IN · 上游供應商</div><div class="num">${cu.n}<small> 家</small></div><div class="sub">${sub(cu) || '—'}</div></div>
        <div class="smap-count down"><div class="lbl">OUT · 下游客戶</div><div class="num">${cd.n}<small> 家</small></div><div class="sub">${sub(cd) || '—'}</div></div>
      </div>
      <h4 class="smap-h up">⬆ 上游供應商</h4>
      <ul class="smap-list">${relItems(r.up, r.upCat, 'up') || '<li class="smap-item cat">（無資料）</li>'}</ul>
      <h4 class="smap-h down">⬇ 下游客戶</h4>
      <ul class="smap-list">${relItems(r.down, r.downCat, 'down') || '<li class="smap-item cat">（無資料）</li>'}</ul>
      <p class="smap-note">「類別」是產業鏈圖裡沒有指名特定公司的項目（例如原物料、終端用戶群），只列出不畫線。標「依○○的客戶／供應商清單」的，是從對方那一檔的產業鏈資料反推回來的。</p>
      <button type="button" class="smap-open">🌳 開啟 ${esc(s.name)} 的完整產業鏈與財報彈窗</button>`;

    p.querySelectorAll('.smap-item[data-key]').forEach(li => {
      li.addEventListener('mouseenter', () => highlight(li.dataset.key));
      li.addEventListener('mouseleave', () => highlight(null));
      li.addEventListener('focus', () => highlight(li.dataset.key));
      li.addEventListener('blur', () => highlight(null));
      if (li.dataset.go) {
        const go = () => select(li.dataset.go, true);
        li.addEventListener('click', go);
        li.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); go(); } });
      }
    });
    const btn = p.querySelector('.smap-open');
    if (btn) btn.addEventListener('click', () => state.openModal && state.openModal(id));
  }

  function highlight(key) {
    state.hoverKey = key;
    state.svg.classList.toggle('has-hl', !!key);
    state.edges.forEach(ed => ed.g.classList.toggle('hl', ed.key === key));
    const id = key ? key.split(':')[1] : null;
    state.nodes.forEach(n => n.g.classList.toggle('hl', n.id === id));
    state.badges.forEach((b, region) => {
      const on = !!key && state.edges.some(ed => ed.key === key && ed.region === region);
      b.el.classList.toggle('hl', on);
    });
  }

  /* ---------- 7. 提示框 ---------- */
  function showTip(id, ev) {
    const e = state.ents[id], s = state.byId[id];
    let html = `<b>${esc(e.name)}</b> <span class="mono">${esc(id)}</span>`;
    if (s) html += `<br>${esc((GROUPS[s.subGroup] || {}).n || '')}`;
    if (e.address) html += `<br><span class="muted">${esc(e.address.replace(/^\(\d+\)/, ''))}</span>`;
    if (!s && state.selected) {
      const c = state.view && state.view.connected.get(id);
      if (c) html += `<br>${c.up && c.down ? '既是供應商也是客戶' : c.up ? '上游供應商' : '下游客戶'}（對 ${esc(state.byId[state.selected].name)}）`;
    }
    state.tip.innerHTML = html;
    state.tip.style.display = 'block';
    moveTip(ev);
  }
  function moveTip(ev) {
    const r = state.stage.getBoundingClientRect();
    const x = ev.clientX - r.left, y = ev.clientY - r.top;
    const tw = state.tip.offsetWidth;
    state.tip.style.transform = `translate(${Math.min(x + 14, r.width - tw - 6)}px,${y + 14}px)`;
  }
  function hideTip() { state.tip.style.display = 'none'; }

  /* ---------- 8. 選取與視角 ---------- */
  function select(id, fly) {
    state.selected = id;
    hideTip();
    renderChips();
    renderPanel();
    rebuild();
    state.stage.classList.toggle('has-sel', !!id);
    if (fly && state.map) {
      if (!id) { fitAll(); return; }
      const pts = [[state.ents[id].lat, state.ents[id].lng]];
      state.view.connected.forEach((_, k) => { const e = state.ents[k]; if (e.lat != null) pts.push([e.lat, e.lng]); });
      // 上方留給工具列；有海外連線時右側與上方再留給地區標籤
      const narrow = state.map.getSize().x < 520;
      const ov = state.view.overseas.size > 0;
      const tl = narrow ? [30, 64] : [60, 70], br = narrow ? [ov ? 70 : 30, 30] : [ov ? 130 : 60, 50];
      if (pts.length === 1) state.map.flyTo(pts[0], Math.max(state.map.getZoom(), 9), { duration: 0.7 });
      else state.map.flyToBounds(L.latLngBounds(pts), { paddingTopLeft: tl, paddingBottomRight: br, maxZoom: 10.5, duration: 0.8 });
    }
  }
  function fitAll() {
    const pts = state.stocks.map(s => state.ents[s.id]).filter(e => e && e.lat != null).map(e => [e.lat, e.lng]);
    if (pts.length) state.map.flyToBounds(L.latLngBounds(pts), { paddingTopLeft: [30, 60], paddingBottomRight: [30, 30], duration: 0.7 });
  }
  function fitNorth() {
    const pts = state.stocks.map(s => state.ents[s.id]).filter(e => e && e.lat > 24.5).map(e => [e.lat, e.lng]);
    if (pts.length) state.map.flyToBounds(L.latLngBounds(pts), { paddingTopLeft: [40, 70], paddingBottomRight: [60, 40], duration: 0.7 });
  }

  /* ---------- 9. 初始化 ---------- */
  async function init(stocks, opts) {
    const root = document.getElementById('supplyMapSection');
    if (!root || state.map || !Array.isArray(stocks) || !stocks.length) return;
    state.openModal = opts && opts.openModal;
    state.stocks = stocks;
    stocks.forEach(s => { state.byId[s.id] = s; });
    state.reduceMotion = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    state.stage = root.querySelector('.smap-stage');
    state.panel = root.querySelector('.smap-panel-body');
    state.chipsBox = root.querySelector('.smap-chips');
    const mapEl = root.querySelector('#smapMap');

    let data;
    try {
      const resp = await fetch('data/supply_map.json?t=' + Date.now());
      data = await resp.json();
    } catch (err) {
      console.error('supply_map.json 載入失敗', err);
      mapEl.innerHTML = '<div class="smap-fail">產業地圖資料載入失敗，請重新整理頁面。</div>';
      return;
    }
    state.ents = data.entities || {};
    state.rel = buildRelations(stocks, data);

    renderChips();
    renderPanel();

    if (typeof L === 'undefined') {
      mapEl.innerHTML = '<div class="smap-fail">地圖底圖元件（Leaflet）沒有載入成功，可能是網路或瀏覽器擋掉外部資源。右側的上下游清單仍可使用。</div>';
      return;
    }

    const coarse = window.matchMedia && matchMedia('(pointer: coarse)').matches;
    const map = L.map(mapEl, {
      zoomControl: true, scrollWheelZoom: false, dragging: !coarse, tap: false,
      minZoom: 6, maxZoom: 13, zoomSnap: 0.25, zoomDelta: 0.5,
      maxBounds: [[19.5, 115.5], [28.5, 126.5]], attributionControl: true
    });
    state.map = map;
    // 底圖：Esri 淺灰底圖 + 淺灰地名（免金鑰）。CARTO 的 basemaps 已改成要 API 金鑰，會整片顯示「API KEY REQUIRED」
    const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
    const esriAttr = 'Tiles &copy; <a href="https://www.esri.com/" target="_blank" rel="noopener">Esri</a> &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors, and the GIS user community';
    L.tileLayer(ESRI + 'Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', { maxZoom: 16, attribution: esriAttr }).addTo(map);
    // 地形陰影只到 z9 有資料，再放大會出現「Map data not yet available」浮水印 → 鎖在 z9 放大使用
    L.tileLayer(ESRI + 'World_Terrain_Base/MapServer/tile/{z}/{y}/{x}', { maxNativeZoom: 9, maxZoom: 16, opacity: 0.28, className: 'smap-relief' }).addTo(map);
    // 底圖自帶的地名是英文，改由疊圖畫幾個中文城市名當方位參考（見 CITIES）

    // 疊圖：SVG（線與點）＋ HTML（海外標籤、提示框），都放在地圖容器裡、在圖磚之上
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('class', 'smap-overlay' + (state.reduceMotion ? ' still' : ''));
    state.gCities = el('g', { class: 'smap-cities' }, svg);
    CITIES.forEach(c => { const t = el('text', { class: 'smap-city', 'text-anchor': 'middle' }, state.gCities); t.textContent = c[0]; c.el = t; });
    state.gEdges = el('g', { class: 'smap-edges' }, svg);
    state.gNodes = el('g', { class: 'smap-nodes' }, svg);
    map.getContainer().appendChild(svg);
    state.svg = svg;
    L.DomEvent.disableClickPropagation(svg);
    const badgeLayer = document.createElement('div');
    badgeLayer.className = 'smap-badges';
    map.getContainer().appendChild(badgeLayer);
    state.badgeLayer = badgeLayer;
    const tip = document.createElement('div');
    tip.className = 'smap-tip';
    state.stage.appendChild(tip);
    state.tip = tip;

    // 縮放動畫期間圖磚用 CSS transform 縮放，疊圖跟不上 → 動畫中先淡出，結束再排版
    map.on('zoomstart', () => svg.classList.add('zooming'));
    map.on('zoomend', () => { svg.classList.remove('zooming'); scheduleLayout(); });
    map.on('move resize viewreset', scheduleLayout);

    const pts = stocks.map(s => state.ents[s.id]).filter(e => e && e.lat != null).map(e => [e.lat, e.lng]);
    map.fitBounds(L.latLngBounds(pts), { paddingTopLeft: [30, 60], paddingBottomRight: [30, 30] });

    root.querySelector('[data-smap="all"]').addEventListener('click', () => select(null, true));
    root.querySelector('[data-smap="north"]').addEventListener('click', fitNorth);
    root.querySelector('[data-smap="taiwan"]').addEventListener('click', fitAll);

    if ('ResizeObserver' in window) new ResizeObserver(() => { map.invalidateSize(false); scheduleLayout(); }).observe(mapEl);
    rebuild();
  }

  window.SupplyMap = { init, select: id => select(id, true), _state: state };
})();
