/* =====================================================================
   龍頭個股代表產品 3D 模型（Three.js 即時渲染）
   =====================================================================
   用法：
     <div class="p3d" data-stock="2059"></div>
     <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
     <script src="assets/product-3d.js"></script>
     <script>Product3D.mountAll();</script>

   為什麼是「程式生成」而不是匯入 Blender 模型：
     本站是 GitHub Pages 純靜態託管，零後端。用幾何圖元在瀏覽器端即時
     組出模型，好處是：
       - 不需要任何二進位資產（.glb/.fbx 可以到好幾 MB，拖慢載入）
       - 可拖曳旋轉、可縮放，比靜態渲染圖資訊量更高
       - 改模型就是改這支檔案，不需要重新匯出與上傳
     代價是細節沒有離線建模那麼豐富 —— 這裡的目標是「一眼認得出是什麼
     產品」的示意模型，不是產品型錄等級的擬真渲染。

   各公司的代表產品依 data/sector_stocks.json 的 mainProducts 取營收占比
   最高的那一項，不是憑印象挑的：
     2382 廣達  AI 伺服器與整機櫃 (約 60%，2026-11 法說會推算)
     2357 華碩  電腦系統／筆電／電競 (60%)
     2059 川湖  伺服器重型滑軌 (75%)
     3017 奇鋐  伺服器水冷板與 CDU (50%)
     2395 研華  工業物聯網系統 / 工業電腦 (46%)
     4915 致伸  資訊週邊設備 (40%)

   注意：Three.js 的 canvas 和 Chart.js 一樣，在寬度為 0 的容器裡建立會
   畫不出東西。本專案踩過這個坑，所以 mount 前會檢查容器尺寸，
   並在 ResizeObserver 回報尺寸變化時重新套用。
   ===================================================================== */
(function (global) {
  'use strict';

  var MM = {};   // 共用材質快取

  function mat(key, opts) {
    if (!MM[key]) MM[key] = new THREE.MeshStandardMaterial(opts);
    return MM[key];
  }
  function box(w, h, d, material, x, y, z, parent) {
    var m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
    m.position.set(x || 0, y || 0, z || 0);
    if (parent) parent.add(m);
    return m;
  }
  function cyl(rt, rb, h, seg, material, x, y, z, parent) {
    var m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg || 20), material);
    m.position.set(x || 0, y || 0, z || 0);
    if (parent) parent.add(m);
    return m;
  }

  /* ---------------------------------------------- 2382 廣達：AI 伺服器整機櫃 */
  function buildRack() {
    var g = new THREE.Group();
    var frame = mat('rackFrame', { color: 0x1b2535, metalness: 0.50, roughness: 0.42 });
    var tray = mat('rackTray', { color: 0x33425a, metalness: 0.50, roughness: 0.5 });
    var face = mat('rackFace', { color: 0x4b6080, metalness: 0.50, roughness: 0.55 });
    var led = mat('rackLed', { color: 0x22d3ee, emissive: 0x22d3ee, emissiveIntensity: 1.5, roughness: 0.3 });
    var ledR = mat('rackLedR', { color: 0xf87171, emissive: 0xf87171, emissiveIntensity: 1.1, roughness: 0.3 });

    // 機櫃本體（背板與兩側）
    box(2.1, 4.2, 0.08, frame, 0, 0, -0.72, g);
    box(0.09, 4.2, 1.5, frame, -1.0, 0, 0, g);
    box(0.09, 4.2, 1.5, frame, 1.0, 0, 0, g);
    box(2.1, 0.12, 1.5, frame, 0, 2.16, 0, g);   // 頂蓋
    box(2.1, 0.22, 1.5, frame, 0, -2.2, 0, g);   // 底座

    // 運算托盤：GB200 NVL72 以多層運算節點堆疊為特徵
    var n = 16, top = 1.9, step = 0.235;
    for (var i = 0; i < n; i++) {
      var y = top - i * step;
      box(1.86, 0.17, 1.38, tray, 0, y, 0.02, g);
      box(1.86, 0.17, 0.05, face, 0, y, 0.72, g);          // 前面板
      box(0.06, 0.05, 0.02, i % 5 === 0 ? ledR : led, -0.78, y, 0.755, g);
      box(0.06, 0.05, 0.02, led, -0.66, y, 0.755, g);
      // 前面板散熱開孔
      for (var k = 0; k < 6; k++) {
        box(0.12, 0.09, 0.015, frame, -0.3 + k * 0.17, y, 0.757, g);
      }
    }
    // 頂部匯流排／水冷快接
    box(1.7, 0.2, 0.3, mat('rackBus', { color: 0x0ea5e9, metalness: 0.50, roughness: 0.4 }), 0, 2.05, 0.55, g);
    return g;
  }

  /* ---------------------------------------------- 2357 華碩：電競筆電 */
  function buildLaptop() {
    var g = new THREE.Group();
    var shell = mat('lapShell', { color: 0x2a2f38, metalness: 0.50, roughness: 0.38 });
    var key = mat('lapKey', { color: 0x434b5a, metalness: 0.30, roughness: 0.7 });
    var panel = mat('lapPanel', { color: 0x0b1222, metalness: 0.20, roughness: 0.25,
      emissive: 0x11336b, emissiveIntensity: 0.65 });
    var rgb = mat('lapRgb', { color: 0xff2d78, emissive: 0xff2d78, emissiveIntensity: 1.6, roughness: 0.3 });
    var accent = mat('lapAccent', { color: 0xff3b30, metalness: 0.40, roughness: 0.5 });

    // 機身底座
    box(3.0, 0.16, 2.1, shell, 0, -0.5, 0, g);
    // 鍵盤
    var cols = 14, rows = 5;
    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < cols; c++) {
        var isWASD = (r === 2 && c === 2) || (r === 1 && c === 2) || (r === 2 && c === 1) || (r === 2 && c === 3);
        box(0.16, 0.05, 0.16, isWASD ? accent : key,
            -1.12 + c * 0.175, -0.4, -0.52 + r * 0.19, g);
      }
    }
    box(0.8, 0.03, 0.45, mat('lapPad', { color: 0x363d4a, metalness: 0.30, roughness: 0.6 }), 0, -0.405, 0.63, g);
    // 前緣 RGB 燈條（電競特徵）
    box(2.7, 0.04, 0.05, rgb, 0, -0.56, 1.04, g);

    // 螢幕（掀開角度）
    var lid = new THREE.Group();
    box(3.0, 1.95, 0.09, shell, 0, 0.97, 0, lid);
    box(2.8, 1.72, 0.02, panel, 0, 0.97, 0.06, lid);
    box(0.26, 0.26, 0.03, rgb, 0, 1.78, -0.06, lid);   // 背蓋發光標誌
    lid.position.set(0, -0.56, -1.0);
    lid.rotation.x = -0.32;
    g.add(lid);
    return g;
  }

  /* ---------------------------------------------- 2059 川湖：伺服器重型滑軌 */
  function buildRail() {
    var g = new THREE.Group();
    var outer = mat('railOuter', { color: 0x8d959f, metalness: 0.50, roughness: 0.3 });
    var mid = mat('railMid', { color: 0xb4bcc5, metalness: 0.50, roughness: 0.26 });
    var inner = mat('railInner', { color: 0xd6dce2, metalness: 0.50, roughness: 0.22 });
    var ball = mat('railBall', { color: 0xf1f5f9, metalness: 0.50, roughness: 0.12 });
    var bolt = mat('railBolt', { color: 0x475569, metalness: 0.50, roughness: 0.35 });

    // 三節伸縮：外軌 / 中軌 / 內軌（川湖的核心是這組滾珠伸縮結構）
    box(4.2, 0.52, 0.26, outer, -0.2, 0, 0, g);
    box(4.2, 0.1, 0.3, outer, -0.2, 0.22, 0, g);        // 上翼
    box(4.2, 0.1, 0.3, outer, -0.2, -0.22, 0, g);       // 下翼
    box(3.5, 0.38, 0.19, mid, 0.5, 0, 0.03, g);
    box(2.9, 0.28, 0.13, inner, 1.1, 0, 0.06, g);

    // 滾珠保持器
    for (var i = 0; i < 14; i++) {
      var s = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 10), ball);
      s.position.set(-1.9 + i * 0.3, 0.2, 0.1);
      g.add(s);
      var s2 = s.clone(); s2.position.y = -0.2; g.add(s2);
    }
    // 兩端機架安裝托架（免工具快拆）
    [[-2.26, -1], [2.5, 1]].forEach(function (p) {
      box(0.14, 0.9, 0.5, bolt, p[0], 0, 0, g);
      box(0.1, 0.9, 0.12, bolt, p[0] + 0.1 * p[1], 0, 0.3, g);
      for (var k = -1; k <= 1; k++) {
        cyl(0.06, 0.06, 0.1, 12, bolt, p[0], k * 0.3, 0.26, g).rotation.x = Math.PI / 2;
      }
    });
    return g;
  }

  /* ---------------------------------------------- 3017 奇鋐：水冷板與 CDU */
  function buildCooling() {
    var g = new THREE.Group();
    var copper = mat('coolCopper', { color: 0xc07c3a, metalness: 0.50, roughness: 0.26 });
    var fin = mat('coolFin', { color: 0xd79455, metalness: 0.50, roughness: 0.32 });
    var blk = mat('coolBlk', { color: 0x2f3b4a, metalness: 0.50, roughness: 0.45 });
    var tube = mat('coolTube', { color: 0x1f2937, metalness: 0.40, roughness: 0.6 });
    var water = mat('coolWater', { color: 0x38bdf8, emissive: 0x0ea5e9, emissiveIntensity: 0.8, roughness: 0.3 });

    // 冷板本體（直接貼在 GPU 上的銅底）
    box(2.0, 0.22, 2.0, copper, 0, -0.9, 0, g);
    box(1.7, 0.1, 1.7, blk, 0, -1.05, 0, g);     // 底面導熱介面
    // 鰭片陣列
    for (var i = 0; i < 22; i++) {
      box(0.05, 0.5, 1.8, fin, -0.86 + i * 0.082, -0.52, 0, g);
    }
    // 上蓋與分流腔
    box(2.0, 0.3, 2.0, blk, 0, -0.1, 0, g);
    box(1.3, 0.34, 0.6, water, 0, 0.14, 0, g);

    // 進出水管路（CDU 快接）
    [-0.55, 0.55].forEach(function (x, idx) {
      cyl(0.13, 0.13, 1.1, 18, tube, x, 0.75, 0, g);
      cyl(0.16, 0.16, 0.16, 18, idx ? water : water, x, 1.34, 0, g);
      var el = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.12, 12, 20, Math.PI / 2), tube);
      el.position.set(x + (idx ? 0.28 : -0.28), 1.34, 0);
      el.rotation.z = idx ? 0 : Math.PI / 2;
      el.rotation.y = idx ? 0 : 0;
      g.add(el);
    });
    // CDU 分歧管
    box(2.3, 0.26, 0.4, blk, 0, 1.78, 0, g);
    box(2.0, 0.08, 0.16, water, 0, 1.78, 0.2, g);
    return g;
  }

  /* ---------------------------------------------- 2395 研華：工業電腦 IPC */
  function buildIPC() {
    var g = new THREE.Group();
    var body = mat('ipcBody', { color: 0x5a6675, metalness: 0.50, roughness: 0.34 });
    var fin = mat('ipcFin', { color: 0x6f7c8c, metalness: 0.50, roughness: 0.3 });
    var front = mat('ipcFront', { color: 0x2b3440, metalness: 0.50, roughness: 0.55 });
    var port = mat('ipcPort', { color: 0x9aa5b1, metalness: 0.50, roughness: 0.28 });
    var ledG = mat('ipcLedG', { color: 0x4ade80, emissive: 0x22c55e, emissiveIntensity: 1.4, roughness: 0.3 });
    var brand = mat('ipcBrand', { color: 0xe8552d, metalness: 0.30, roughness: 0.6 });

    // 無風扇機殼（工業電腦的代表特徵就是整機當散熱片）
    box(2.4, 1.5, 1.8, body, 0, 0, 0, g);
    for (var i = 0; i < 17; i++) {
      box(0.07, 0.42, 1.76, fin, -1.1 + i * 0.138, 0.95, 0, g);
    }
    box(2.4, 0.1, 1.8, body, 0, 1.2, 0, g);
    // 前面板與 I/O
    box(2.42, 1.5, 0.06, front, 0, 0, 0.93, g);
    box(0.5, 0.12, 0.03, brand, -0.86, 0.52, 0.97, g);     // 品牌色標
    for (var k = 0; k < 4; k++) {
      box(0.2, 0.12, 0.05, port, -0.78 + k * 0.26, 0.05, 0.97, g);   // USB
    }
    box(0.3, 0.2, 0.06, port, 0.5, 0.05, 0.97, g);          // LAN
    box(0.3, 0.2, 0.06, port, 0.88, 0.05, 0.97, g);
    cyl(0.1, 0.1, 0.08, 16, port, 0.5, -0.45, 0.97, g).rotation.x = Math.PI / 2;   // 電源
    cyl(0.13, 0.13, 0.08, 16, port, 0.88, -0.45, 0.97, g).rotation.x = Math.PI / 2;
    [0, 1, 2].forEach(function (j) {
      box(0.07, 0.07, 0.03, ledG, -0.86 + j * 0.14, -0.45, 0.97, g);
    });
    // 背面 DIN 導軌固定座（工業現場安裝）
    box(2.0, 0.5, 0.12, front, 0, -0.2, -0.95, g);
    return g;
  }

  /* ---------------------------------------------- 4915 致伸：資訊週邊（鍵盤） */
  function buildKeyboard() {
    var g = new THREE.Group();
    var base = mat('kbBase', { color: 0x2b303a, metalness: 0.50, roughness: 0.48 });
    var plate = mat('kbPlate', { color: 0x3b424f, metalness: 0.50, roughness: 0.4 });
    var key = mat('kbKey', { color: 0x4d5666, metalness: 0.25, roughness: 0.72 });
    var keyA = mat('kbKeyA', { color: 0x22d3ee, emissive: 0x0891b2, emissiveIntensity: 0.9, roughness: 0.5 });
    var cable = mat('kbCable', { color: 0x1f2937, metalness: 0.30, roughness: 0.75 });

    box(3.6, 0.2, 1.5, base, 0, -0.18, 0, g);
    box(3.44, 0.06, 1.36, plate, 0, -0.05, 0, g);
    // 鍵帽陣列
    var layout = [15, 15, 14, 13, 9];
    for (var r = 0; r < layout.length; r++) {
      var cols = layout[r];
      var w = cols * 0.21;
      for (var c = 0; c < cols; c++) {
        var isAccent = (r === 4 && c === 4) || (r === 0 && c === 0);
        box(0.175, 0.09, 0.175, isAccent ? keyA : key,
            -w / 2 + 0.105 + c * 0.21, 0.03, -0.5 + r * 0.24, g);
      }
    }
    // 傳輸線
    for (var i = 0; i < 10; i++) {
      var t = i / 9;
      cyl(0.035, 0.035, 0.16, 8, cable,
          -0.1 + Math.sin(t * 2.4) * 0.5, -0.2 - t * 0.05, -0.82 - t * 0.75, g);
    }
    return g;
  }

  var BUILDERS = {
    '2382': { build: buildRack, label: 'AI 伺服器整機櫃（GB200 NVL72 概念）', share: '營收占比約六成', dist: 7.4, tilt: 0.0 },
    '2357': { build: buildLaptop, label: '電競筆電（ROG 系列概念）', share: '電腦系統營收占比 60%', dist: 6.4, tilt: 0.18 },
    '2059': { build: buildRail, label: '伺服器重型滾珠滑軌（三節伸縮）', share: '營收占比 75%', dist: 7.2, tilt: 0.25 },
    '3017': { build: buildCooling, label: '伺服器水冷板與 CDU 分歧管', share: '營收占比 50%', dist: 6.8, tilt: 0.1 },
    '2395': { build: buildIPC, label: '無風扇工業電腦（IPC）', share: '工業物聯網營收占比 46%', dist: 6.0, tilt: 0.12 },
    '4915': { build: buildKeyboard, label: '資訊週邊設備（鍵盤）', share: '營收占比 40%', dist: 6.2, tilt: 0.3 }
  };

  /* ---------------------------------------------- 掛載 */
  function mount(el, id) {
    var cfg = BUILDERS[id];
    if (!cfg) { el.innerHTML = '<div class="p3d-msg">這檔尚未建立代表產品模型。</div>'; return null; }
    if (typeof THREE === 'undefined') {
      el.innerHTML = '<div class="p3d-msg">3D 元件載入失敗（Three.js 未載入），不影響本頁其他內容。</div>';
      return null;
    }

    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (e) {
      el.innerHTML = '<div class="p3d-msg">你的瀏覽器不支援 WebGL，無法顯示 3D 模型。</div>';
      return null;
    }
    renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, 2));
    el.appendChild(renderer.domElement);

    // 燈光：主光 + 補光 + 輪廓光，讓金屬面有層次
    scene.add(new THREE.HemisphereLight(0xe8f2ff, 0x35465c, 1.25));
    var key = new THREE.DirectionalLight(0xffffff, 1.85); key.position.set(5, 7, 6); scene.add(key);
    var fill = new THREE.DirectionalLight(0xaed4ff, 0.95); fill.position.set(-6, 2, 4); scene.add(fill);
    var rim = new THREE.DirectionalLight(0x7dd3fc, 1.0); rim.position.set(-2, 4, -7); scene.add(rim);
    var front = new THREE.DirectionalLight(0xffffff, 0.75); front.position.set(0, 1.5, 9); scene.add(front);
    var under = new THREE.DirectionalLight(0x93c5fd, 0.4); under.position.set(0, -6, 2); scene.add(under);

    var model = cfg.build();
    var pivot = new THREE.Group();
    pivot.add(model);
    scene.add(pivot);
    pivot.rotation.x = cfg.tilt;
    pivot.rotation.y = -0.55;

    var dist = cfg.dist;
    var dragging = false, lastX = 0, lastY = 0, auto = true, velY = 0.0032;

    function resize() {
      var w = el.clientWidth, h = el.clientHeight;
      if (!w || !h) return false;      // 容器還沒有尺寸就不要建立，否則畫不出來
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      return true;
    }
    function place() {
      camera.position.set(0, 0.6, dist);
      camera.lookAt(0, 0, 0);
    }

    function onDown(e) {
      dragging = true; auto = false;
      var p = e.touches ? e.touches[0] : e;
      lastX = p.clientX; lastY = p.clientY;
      el.classList.add('p3d-dragging');
    }
    function onMove(e) {
      if (!dragging) return;
      var p = e.touches ? e.touches[0] : e;
      pivot.rotation.y += (p.clientX - lastX) * 0.008;
      pivot.rotation.x += (p.clientY - lastY) * 0.005;
      pivot.rotation.x = Math.max(-0.9, Math.min(1.0, pivot.rotation.x));
      lastX = p.clientX; lastY = p.clientY;
      if (e.cancelable) e.preventDefault();
    }
    function onUp() { dragging = false; el.classList.remove('p3d-dragging'); }

    el.addEventListener('mousedown', onDown);
    global.addEventListener('mousemove', onMove);
    global.addEventListener('mouseup', onUp);
    el.addEventListener('touchstart', onDown, { passive: true });
    el.addEventListener('touchmove', onMove, { passive: false });
    el.addEventListener('touchend', onUp);
    el.addEventListener('wheel', function (e) {
      dist = Math.max(cfg.dist * 0.62, Math.min(cfg.dist * 1.55, dist + e.deltaY * 0.0035));
      place();
      e.preventDefault();
    }, { passive: false });

    place();
    var ready = resize();
    if (global.ResizeObserver) {
      new ResizeObserver(function () { resize(); }).observe(el);
    } else {
      global.addEventListener('resize', resize);
    }

    (function loop() {
      requestAnimationFrame(loop);
      if (!ready) ready = resize();
      if (!ready) return;
      if (auto) pivot.rotation.y += velY;
      renderer.render(scene, camera);
    })();

    return { scene: scene, model: model, reset: function () { auto = true; pivot.rotation.set(cfg.tilt, -0.55, 0); dist = cfg.dist; place(); } };
  }

  function mountAll(root) {
    var nodes = (root || document).querySelectorAll('[data-stock-3d]');
    var made = [];
    for (var i = 0; i < nodes.length; i++) {
      made.push(mount(nodes[i], nodes[i].getAttribute('data-stock-3d')));
    }
    return made;
  }

  function info(id) { return BUILDERS[id] || null; }

  global.Product3D = { mount: mount, mountAll: mountAll, info: info, builders: BUILDERS };
})(window);
