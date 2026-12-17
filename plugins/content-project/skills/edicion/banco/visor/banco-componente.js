/* Banco Content Project · runtime común de cada animación.
   Cada componente lo carga en su <head>:  <script src="../../visor/banco-componente.js"></script>
   - Aplica sus ajustes (../ajustes.json) y su estilo (../../estilos.json) ANTES de que se monte: colores, fondo.
   - Cuando la animación está lista, cambia los textos editados.
   - Da un mando común al visor y al render: BANCO.seek(t), BANCO.dur, BANCO.listo (promesa).
   Funciona con las 3 clases de componentes del banco: GSAP/HyperFrames (window.__timelines.main),
   páginas con window.seek(t) (overlays de reels, collage) y escenas del motor de explicativos (window.__listo). */
(function () {
  const sync = (url) => { try { const x = new XMLHttpRequest(); x.open('GET', url + '?v=' + Date.now(), false); x.send(); return x.status === 200 ? JSON.parse(x.responseText) : null; } catch (e) { return null; } };
  const enVisor = location.search.includes('banco');          // dentro del visor o del render: sin reproducción propia
  const ajustes = sync('../ajustes.json') || {};
  const estilos = sync('../../estilos.json') || [];
  const corte = window.BANCO_CORTE || {};                      // {t0, t1} cuando la animación es un tramo de una página más larga
  const B = window.BANCO = { ajustes, corte, vel: +ajustes.velocidad || 1, t0: +corte.t0 || 0, dur: 0, listoYa: false };

  // ---- colores: estilo elegido y luego los colores sueltos
  const raiz = document.documentElement;
  const DEF = { '--acento': '#F5C53A', '--alerta': '#FF5A4E', '--crema': '#F4EDE0', '--negro': '#0D0B08', '--detalle': '#9DB9DA', '--texto': '#FFFFFF' };
  const est = estilos.find((e) => e.nombre === ajustes.estilo);
  const vars = Object.assign({}, window.BANCO_VARS || {}, est ? est.vars : {}, ajustes.vars || {});
  Object.entries(Object.assign({}, DEF, vars)).forEach(([k, v]) => raiz.style.setProperty(k, v));
  B.color = (v) => getComputedStyle(raiz).getPropertyValue(v).trim() || DEF[v] || '#F5C53A';
  window.BANCO_C = B.color;
  if (est && est.fuente) raiz.style.setProperty('--fuente', est.fuente);

  // ---- fondo de muestra (para ver sobre qué va la animación). No se guarda en el componente.
  const fondo = new URLSearchParams(location.search).get('fondo') || ajustes.fondo || window.BANCO_FONDO || 'original';
  const FONDOS = {
    oscuro: 'radial-gradient(1100px 900px at 50% 38%, #2A2318 0%, #0D0B08 72%)',
    claro: '#F4EDE0', verde: '#00B140', imagen: 'url(../fondo.jpg) center / cover no-repeat #0D0B08', transparente: 'transparent',
  };
  if (FONDOS[fondo]) {
    const s = document.createElement('style');
    s.textContent = `html,body{background:${FONDOS[fondo]} !important}`;
    document.head.appendChild(s);
  }

  // ---- mando común
  const motor = () => {
    const tl = window.__timelines && window.__timelines.main;
    if (tl) return { dur: tl.duration(), seek: (t) => tl.seek(t, false) };
    if (typeof window.seek === 'function' && (window.__ready || window.__listo)) {
      let dl = 0; try { dl = DUR; } catch (e) {}  // const DUR de la página (collage, overlays)
      const d = window.__dur || window.DUR || dl || +document.body.dataset.duracion || 10;
      return { dur: d, seek: (t) => window.seek(t) };
    }
    return null;
  };
  B.listo = new Promise((ok) => {
    const espera = () => {
      const m = motor();
      if (!m) return setTimeout(espera, 50);
      const total = corte.t1 != null ? corte.t1 - B.t0 : (+ajustes.duracion || m.dur);
      B.dur = total / B.vel;
      B.seek = (t) => { const tt = Math.max(0, Math.min(t, B.dur - 1e-4)); m.seek(B.t0 + tt * B.vel); if (hayTextos()) aplicaTextos(); };
      B.seek(Math.min(B.dur * 0.5, 1.5));
      aplicaTextos();
      B.seek(0);
      B.listoYa = true; ok(B);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => setTimeout(espera, 0)); else setTimeout(espera, 0);
  });

  // ---- textos: cada texto visible tiene una clave (su ruta en la página) y se puede cambiar
  const ruta = (el) => { const p = []; while (el && el !== document.body) { p.unshift([...el.parentNode.children].indexOf(el)); el = el.parentNode; } return p.join('.'); };
  const nodos = () => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.nodeValue.trim() && !/^(SCRIPT|STYLE|NOSCRIPT)$/.test(n.parentNode.nodeName)) ? 1 : 3 });
    const out = []; let n; while ((n = w.nextNode())) { const el = n.parentNode; const hermanos = [...el.childNodes].filter((c) => c.nodeType === 3); out.push({ n, el, clave: ruta(el) + ':' + hermanos.indexOf(n) }); }
    return out;
  };
  const opac = (el) => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= +cs.opacity; } return o; };
  const hayTextos = () => Object.keys(ajustes.textos || {}).length > 0;
  function aplicaTextos() { const T = ajustes.textos || {}; if (!Object.keys(T).length) return; nodos().forEach((x) => { if (T[x.clave] != null) x.n.nodeValue = T[x.clave]; }); }
  B.aplicaTextos = aplicaTextos;
  // lista de textos que se ven en algún momento de la animación (muestrea 8 instantes)
  B.textos = () => {
    const vistos = new Map(), lista = nodos();
    for (let i = 0; i < 8; i++) {
      B.seek(B.dur * (i + 0.5) / 8);
      lista.forEach((x) => { if (vistos.has(x.clave)) return; const r = x.el.getBoundingClientRect(); if (r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < 1920 && r.right > 0 && r.left < 1080 && opac(x.el) > 0.05) vistos.set(x.clave, x.n.nodeValue); });
    }
    return [...vistos.entries()].map(([clave, texto]) => ({ clave, texto }));
  };
  B.ponTexto = (clave, valor) => { nodos().forEach((x) => { if (x.clave === clave) x.n.nodeValue = valor; }); };
  B.ponVar = (k, v) => raiz.style.setProperty(k, v);
  B.variables = () => {
    const out = {};
    for (const sh of document.styleSheets) { let reglas; try { reglas = sh.cssRules; } catch (e) { continue; }
      for (const r of reglas) if (r.selectorText === ':root') for (const p of r.style) if (p.startsWith('--')) out[p] = r.style.getPropertyValue(p).trim(); }
    for (const p of raiz.style) if (p.startsWith('--')) out[p] = raiz.style.getPropertyValue(p).trim();
    return out;
  };
  B.raiz = () => document.querySelector('#root, #st, #lienzo') || document.body;
  B.enVisor = enVisor;
})();
