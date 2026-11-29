// Graba el recorrido de SynHub y escribe out/chapters.json con los tiempos de cada capítulo.
// Requiere los datos de scripts/seed-data.py (usuarios alexiel y lucia.torres, contraseña hola1234).
//   npm i playwright-core && APP_URL=https://<dominio> node scripts/recorrido/record.js
// Luego: ffmpeg -i out/*.webm -c:v libx264 -pix_fmt yuv420p -crf 26 -movflags +faststart synhub-recorrido.mp4
// y actualizar TOUR_CHAPTERS/TOUR_DURATION en frontend/src/app/tour (los inicios salen de out/chapters.json).
const { chromium } = require('playwright-core');
const fs = require('fs');

const APP = process.env.APP_URL || 'http://localhost:4200';
const OUT = __dirname + '/out';
const W = 1280, H = 720;
const LEADER = { u: 'alexiel', p: 'hola1234' };
const MEMBER = { u: 'lucia.torres', p: 'hola1234' };

const overlay = () => {
  const css = `
    #demo-cap{position:fixed;left:24px;bottom:24px;z-index:2147483646;max-width:640px;padding:14px 18px;border-radius:14px;
      background:rgba(12,22,38,.88);color:#fff;font:500 15px/1.45 -apple-system,system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.25);
      transition:opacity .3s}
    #demo-cap b{display:block;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#8fc1ff;margin-bottom:4px}
    #demo-cur{position:fixed;z-index:2147483647;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;pointer-events:none;
      background:rgba(255,255,255,.35);border:2px solid #1a4e85;box-shadow:0 0 0 3px rgba(74,144,226,.35);transition:transform .12s}
    #demo-cur.down{transform:scale(.7);background:rgba(74,144,226,.6)}`;
  const mount = () => {
    if (document.getElementById('demo-cap')) return;
    const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    const cap = document.createElement('div'); cap.id = 'demo-cap'; cap.style.opacity = '0'; document.body.appendChild(cap);
    const cur = document.createElement('div'); cur.id = 'demo-cur'; document.body.appendChild(cur);
    const saved = sessionStorage.getItem('demo-cap');
    if (saved) { cap.innerHTML = saved; cap.style.opacity = '1'; }
    const pos = JSON.parse(sessionStorage.getItem('demo-cur') || '[640,360]');
    cur.style.left = pos[0] + 'px'; cur.style.top = pos[1] + 'px';
    addEventListener('mousemove', e => { cur.style.left = e.clientX + 'px'; cur.style.top = e.clientY + 'px';
      sessionStorage.setItem('demo-cur', JSON.stringify([e.clientX, e.clientY])); }, true);
    addEventListener('mousedown', () => cur.classList.add('down'), true);
    addEventListener('mouseup', () => cur.classList.remove('down'), true);
  };
  window.__cap = (label, text) => {
    mount();
    const html = `<b>${label}</b>${text}`;
    sessionStorage.setItem('demo-cap', html);
    const cap = document.getElementById('demo-cap'); cap.innerHTML = html; cap.style.opacity = '1';
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', mount); else mount();
};


(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } }, locale: 'es-PE' });
  await ctx.addInitScript(overlay);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const t0 = Date.now();
  const chapters = [];
  const log = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(1) + 's', ...a);
  const pause = ms => p.waitForTimeout(ms);
  const chapter = async (id, title, text, ai) => {
    chapters.push({ id, title, text, ai: !!ai, start: Math.max(0, (Date.now() - t0) / 1000 - 0.2) });
    await p.evaluate(([l, t]) => window.__cap(l, t), [`${String(chapters.length).padStart(2, '0')} · ${title}`, text]);
    log('capítulo', title);
  };
  const say = async text => p.evaluate(([l, t]) => window.__cap(l, t), [`${String(chapters.length).padStart(2, '0')} · ${chapters.at(-1).title}`, text]);
  const moveTo = async loc => {
    await loc.scrollIntoViewIfNeeded();
    const b = await loc.boundingBox();
    if (!b) throw new Error('sin caja');
    const x = b.x + b.width / 2, y = b.y + b.height / 2;
    await p.mouse.move(x, y, { steps: 18 });
    return [x, y];
  };
  const click = async loc => { const [x, y] = await moveTo(loc); await pause(250); await p.mouse.click(x, y); await pause(600); };
  const hover = async (loc, ms = 1600) => { await moveTo(loc); await pause(ms); };
  const type = async (loc, text) => { await click(loc); await loc.pressSequentially(text, { delay: 35 }); await pause(300); };
  const step = async (name, fn) => { try { await fn(); } catch (e) { log('PASO FALLÓ:', name, e.message.split('\n')[0]); } };
  const nav = label => click(p.locator('nav, aside').getByText(label, { exact: true }).first());
  const scrollBy = async (dy, ms = 900) => { await p.mouse.wheel(0, dy); await pause(ms); };
  const group = name => click(p.locator('button, a, div').filter({ hasText: new RegExp('^\\s*[A-Z]?\\s*' + name + '\\s*$') }).last());

  const login = async (cred, intro) => {
    await p.goto(APP + '/auth/sign-in'); await p.waitForLoadState('networkidle'); await pause(800);
    if (intro) await chapter('login', 'Inicio de sesión', intro);
    await type(p.locator('input[formcontrolname=username]'), cred.u);
    await type(p.locator('input[formcontrolname=password]'), cred.p);
    await click(p.locator('button[type=submit]'));
    await p.waitForURL('**/home', { timeout: 20000 }); await pause(1800);
  };
  const logout = async () => { await click(p.getByText('Cerrar Sesión').first()); await pause(1200); };

  await login(LEADER, 'Alexiel, líder de varios equipos, entra con su usuario y contraseña.');

  await chapter('panel', 'Panel principal', 'Resumen de sus espacios de miembro y de líder, con los totales de grupos y tareas.');
  await pause(1800);
  await step('scroll panel', async () => { await scrollBy(450, 1500); await scrollBy(450, 1500); await scrollBy(-900, 800); });

  await chapter('grupos', 'Grupos liderados', 'Cada grupo tiene código de invitación, integrantes y su propio espacio de trabajo.');
  await step('ir a grupos', () => nav('Grupos Liderados'));
  await pause(1500);
  await step('abrir grupo', async () => {
    await click(p.getByText('Diseño UX', { exact: true }).first());
    await pause(1800);
    await say('Ve a sus integrantes, puede quitarlos o invitar a otros por nombre de usuario.');
    await scrollBy(450, 1800);
  });
  await chapter('metricas', 'Métricas del grupo', 'Distribución de la carga por integrante, tareas vencidas, en curso y terminadas.');
  await step('metricas', async () => { await scrollBy(500, 2200); await scrollBy(500, 2200); await scrollBy(-1450, 800); });

  await chapter('tareas', 'Gestión de tareas', 'Tareas del grupo con filtros por estado y etiquetas de dificultad, contexto y urgencia.');
  await step('ir a tareas', () => nav('Gestión de Tareas'));
  await pause(1500);
  await step('filtros', async () => {
    await click(p.getByRole('button', { name: 'En progreso', exact: true }));
    await click(p.getByRole('button', { name: 'Completadas', exact: true }));
    await click(p.getByRole('button', { name: 'Vencidas', exact: true }));
    await click(p.getByRole('button', { name: 'Todas', exact: true }));
  });
  await step('hover', async () => { await say('Al pasar el mouse por una etiqueta se explica la escala.'); await hover(p.locator('article span.cursor-help').first(), 2200); });
  await step('otro grupo', async () => { await say('El líder cambia de grupo con un clic.'); await click(p.locator('button', { hasText: 'Soporte Técnico' }).first()); await pause(1800); await scrollBy(500, 1400); await scrollBy(-500, 600); });

  await chapter('ia-crear', 'IA · Sugerir al crear una tarea', 'Al escribir la tarea, la IA propone dificultad, contexto, urgencia y etiquetas, y todo es editable.', true);
  await step('formulario IA', async () => {
    await click(p.getByRole('link', { name: /Crear Tarea/ }).first()); await pause(1200);
    await type(p.locator('input[name=title]'), 'Diseñar landing de la campaña navideña');
    await type(p.locator('textarea[name=description]'), 'Página responsive con hero animado, formulario de registro y prueba A/B del botón principal. Debe estar lista antes del lanzamiento.');
    await click(p.getByRole('button', { name: /Sugerir con IA/ }));
    await say('La IA está analizando el texto de la tarea…');
    await p.locator('label', { hasText: 'Dificultad' }).first().waitFor({ timeout: 45000 });
    await pause(800);
    await say('Sugerencia lista. El tooltip explica por qué la IA decidió cada valor.');
    await hover(p.locator('label', { hasText: 'Dificultad' }).first(), 2800);
    await scrollBy(250, 1200);
    const sel = p.locator('select[name=userId]'); await moveTo(sel); await sel.selectOption({ index: 1 }); await pause(700);
    const d = new Date(Date.now() + 9 * 864e5); const pad = n => String(n).padStart(2, '0');
    await p.locator('input[name=dueDateTime]').fill(`${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T18:00`); await pause(600);
    await click(p.getByRole('button', { name: 'Crear Tarea' }).last());
    await p.waitForURL('**/tasks/leader**', { timeout: 15000 }); await pause(1800);
  });

  await chapter('ia-informe', 'IA · Informe del equipo', 'Con un clic la IA analiza la carga ponderada, los riesgos y propone acciones.', true);
  await step('informe', async () => {
    await click(p.getByRole('button', { name: /Generar informe/ }));
    await say('Generando el informe con las métricas reales del grupo…');
    const card = p.locator('app-ai-report-card');
    await card.locator('h3', { hasText: /^\s*Recomendaciones\s*$/ }).waitFor({ timeout: 90000 });
    await pause(1200);
    await say('Resumen, carga del equipo, riesgos y recomendaciones con nombres y números reales.');
    await moveTo(card.locator('h3').first()); await pause(2200);
    for (let i = 0; i < 5; i++) await scrollBy(180, 1900);
    await scrollBy(-1100, 900);
  });

  await chapter('validaciones', 'Validaciones', 'Entregas por aprobar, modificaciones pedidas y tareas vencidas que el líder reanuda.');
  await step('validaciones', async () => {
    await nav('Validaciones'); await pause(1800);
    await click(p.getByRole('button', { name: 'Entregas', exact: true }));
    await click(p.getByRole('button', { name: 'Modificaciones', exact: true }));
    await click(p.getByRole('button', { name: 'Vencidas', exact: true }));
    await click(p.getByRole('button', { name: 'Todas', exact: true }));
    await click(p.getByRole('button', { name: 'Aprobadas', exact: true }));
    await click(p.getByRole('button', { name: 'Pendientes', exact: true }));
    await scrollBy(450, 1500); await scrollBy(-450, 600);
  });

  await chapter('plan', 'Mi plan', 'El plan define cuántos grupos puedes liderar activos; el que excede el cupo queda bloqueado.');
  await step('plan', async () => { await nav('Mi plan'); await pause(2000); await scrollBy(400, 2000); await scrollBy(-400, 600); });

  await step('logout líder', logout);
  await chapter('miembro', 'Vista de miembro', 'Lucía entra y ve solo sus tareas y los grupos a los que pertenece.');
  await step('login miembro', () => login(MEMBER));
  await step('mis grupos', async () => { await nav('Mis Grupos'); await pause(2000); });
  await step('mis tareas', async () => {
    await nav('Mis Tareas'); await pause(1500);
    await say('Ve solo sus tareas, con la dificultad y la urgencia clasificadas.');
    await hover(p.locator('article span.cursor-help').first(), 1800);
    await click(p.getByRole('button', { name: 'En progreso', exact: true }));
    const card = p.locator('article').filter({ has: p.getByRole('button', { name: /Marcar completada/i }) }).first();
    await say('Cuando termina una tarea, la envía a validación y el líder decide si la aprueba.');
    await click(card.getByRole('button', { name: /Marcar completada/i }));
    await pause(1800);
  });

  await chapter('cierre', 'Cierre de sesión', 'SynHub: gestión de equipos con IA que clasifica tareas y analiza la carga.');
  await step('logout final', logout);
  await pause(2500);

  const total = (Date.now() - t0) / 1000;
  const video = p.video();
  await ctx.close(); await browser.close();
  const path = await video.path();
  fs.writeFileSync(OUT + '/chapters.json', JSON.stringify({ duration: total, chapters }, null, 2));
  console.log('VIDEO', path, 'duración', total.toFixed(1));
})();
