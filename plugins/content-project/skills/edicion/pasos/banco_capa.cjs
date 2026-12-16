// Pinta una animación del banco de animaciones como capa transparente (.webm VP9 con alfa) para ponerla encima del reel.
//   node banco_capa.cjs <carpeta_del_banco> <nombre> <salida.webm> <fps> [ajustes.json]
// ajustes.json (opcional): {"textos": {"texto original": "texto nuevo"}, "velocidad": 1, "vars": {"--acento": "#F5C53A"}}
// Lo usa pasos/graficos.py con los gráficos de tipo "banco" de plan.json. Muestra el progreso fotograma a fotograma.
const path = require('path'), fs = require('fs'), http = require('http'), os = require('os'), { spawn, execSync } = require('child_process');
const [bancoDir, nombre, salida, fpsTxt = '30', ajustesRuta] = process.argv.slice(2);
if (!bancoDir || !nombre || !salida) { console.error('uso: node banco_capa.cjs <banco> <nombre> <salida.webm> <fps> [ajustes.json]'); process.exit(2); }
const extra = ajustesRuta && fs.existsSync(ajustesRuta) ? JSON.parse(fs.readFileSync(ajustesRuta, 'utf8')) : {};
const fps = eval(fpsTxt.replace(/[^0-9./]/g, '')) || 30;

// puppeteer-core: el de la skill (npm install en pasos/) o el que ya hay en el equipo
function cargaPuppeteer() {
  const sitios = [path.join(__dirname, 'node_modules', 'puppeteer-core'), path.join(os.homedir(), '.claude/skills/editar-reels-claude/scripts/node_modules/puppeteer-core')];
  for (const s of sitios) if (fs.existsSync(s)) return require(s);
  console.error('Falta puppeteer-core. Instálalo una vez:  npm install --prefix "' + __dirname + '" puppeteer-core'); process.exit(3);
}
function chrome() {
  const c = [process.env.CHROME_PATH, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    path.join(process.env.LOCALAPPDATA || '', 'Google\\Chrome\\Application\\chrome.exe'), '/usr/bin/google-chrome', '/usr/bin/chromium'];
  for (const p of c) if (p && fs.existsSync(p)) return p;
  console.error('No encuentro Google Chrome. Instálalo o indica su ruta en la variable CHROME_PATH.'); process.exit(3);
}
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.cjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.mp4': 'video/mp4' };
const raiz = path.resolve(bancoDir);
const servidor = http.createServer((q, r) => {
  const ruta = decodeURIComponent(q.url.split('?')[0]);
  const f = path.join(raiz, ruta);
  if (!f.startsWith(raiz)) { r.writeHead(403); return r.end(); }
  if (ruta === `/${nombre}/ajustes.json`) {                     // ajustes de la animación + los del reel + fondo transparente
    let a = {}; try { a = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) {}
    a.fondo = 'transparente';
    if (extra.velocidad) a.velocidad = extra.velocidad;
    if (extra.vars) a.vars = Object.assign({}, a.vars || {}, extra.vars);
    r.writeHead(200, { 'Content-Type': 'application/json' }); return r.end(JSON.stringify(a));
  }
  if (ruta === `/${nombre}/componente/index.html` && (extra.textos || extra.pasos)) {   // textos dentro del código (p. ej. las partículas
    let h = fs.readFileSync(f, 'utf8');                                  // que dibujan '10 h'): se cambian las cadenas exactas
    for (const [k, v] of Object.entries(extra.textos || {})) for (const q of ["'", '"'])
      h = h.split(q + k + q).join(q + String(v).split(q).join('\\' + q) + q);
    if (extra.pasos) h = h.replace('<script>', '<script>window.BANCO_PASOS = ' + JSON.stringify(extra.pasos) + ';</script><script>');
    r.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return r.end(h);
  }
  // banco propio de la persona (00_mi-marca/banco): lo común del banco (visor/…) se sirve desde el banco de la skill
  const comun = path.join(__dirname, '..', 'banco', ruta);
  const f2 = (!fs.existsSync(f) && ruta.startsWith('/visor/') && fs.existsSync(comun)) ? comun : f;
  fs.readFile(f2, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TIPOS[path.extname(f2).toLowerCase()] || 'application/octet-stream' }); r.end(d); });
});
(async () => {
  if (!fs.existsSync(path.join(raiz, nombre, 'componente', 'index.html'))) { console.error(`No existe la animación «${nombre}» en ${raiz}`); process.exit(4); }
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  const url = `http://127.0.0.1:${servidor.address().port}/${encodeURIComponent(nombre)}/componente/index.html?banco&render&fondo=transparente`;
  const puppeteer = cargaPuppeteer();
  const b = await puppeteer.launch({ executablePath: chrome(), headless: 'new', args: ['--hide-scrollbars', '--force-color-profile=srgb'] });
  let codigo = 0;
  try {
    const pg = await b.newPage();
    await pg.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
    pg.on('pageerror', (e) => console.error('  aviso de la animación:', e.message));
    await pg.goto(url, { waitUntil: 'load', timeout: 90000 });
    await pg.waitForFunction('window.BANCO && window.BANCO.listoYa', { timeout: 90000 });
    await pg.evaluate(() => document.fonts && document.fonts.ready);
    // textos del reel: se cambian por su texto original (se vuelven a poner tras cada salto de tiempo)
    await pg.evaluate((T) => {
      const claves = Object.keys(T || {}); if (!claves.length) return;
      const cambia = () => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
        while ((n = w.nextNode())) { const v = n.nodeValue.trim(); if (v && Object.prototype.hasOwnProperty.call(T, v)) n.nodeValue = n.nodeValue.replace(v, T[v]); } };
      const s = window.BANCO.seek; window.BANCO.seek = (t) => { s(t); cambia(); }; cambia();
    }, extra.textos || {});
    const dur = await pg.evaluate(() => window.BANCO.dur);
    const N = Math.max(1, Math.round(dur * fps));
    const sel = await pg.evaluate(() => { const r = window.BANCO.raiz(); if (!r.id) r.id = 'banco-raiz'; return '#' + r.id; });
    const el = await pg.$(sel);
    fs.mkdirSync(path.dirname(path.resolve(salida)), { recursive: true });
    const ff = spawn(process.env.FFMPEG || 'ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '24', '-deadline', 'good', '-cpu-used', '4', '-auto-alt-ref', '0', '-row-mt', '1', salida],
      { stdio: ['pipe', 'inherit', 'inherit'] });
    const t0 = Date.now(); let ultimo = -1;
    for (let i = 0; i < N; i++) {
      await pg.evaluate((x) => window.BANCO.seek(x), i / fps);
      const buf = await el.screenshot({ type: 'png', omitBackground: true });
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
      const pct = Math.floor(((i + 1) / N) * 20);
      if (pct !== ultimo) { ultimo = pct; const s = (Date.now() - t0) / 1000, resta = s / (i + 1) * (N - i - 1);
        process.stdout.write(`  [${'█'.repeat(pct)}${'·'.repeat(20 - pct)}] ${Math.round((i + 1) / N * 100)}% · fotograma ${i + 1}/${N} · faltan ~${Math.ceil(resta)} s\n`); }
    }
    ff.stdin.end(); const rc = await new Promise((r) => ff.on('close', r));
    if (rc !== 0) throw new Error('ffmpeg no pudo escribir ' + salida);
    fs.writeFileSync(salida + '.json', JSON.stringify({ nombre, duracion: dur, fotogramas: N, fps }));
  } catch (e) { console.error(String(e.message || e)); codigo = 1; }
  finally { await b.close(); servidor.close(); }
  process.exit(codigo);
})();
