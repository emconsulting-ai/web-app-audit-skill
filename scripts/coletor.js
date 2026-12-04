/*
 * coletor.js — sondas de coleta não-invasiva para auditoria de aplicação web.
 *
 * Como usar: com a aplicação aberta e AUTENTICADA no navegador do usuário,
 * execute cada bloco no contexto da página (via a ferramenta javascript_tool do
 * Claude-in-Chrome, ou colando no console do DevTools). Todas as sondas são de
 * LEITURA: nenhuma envia payload de ataque nem altera dados.
 *
 * Observações importantes:
 *  - Use `await` no topo (a ferramenta de execução aceita top-level await); NÃO
 *    embrulhe em uma IIFE async que retorna Promise — o resultado pode serializar
 *    como {} se a Promise não for aguardada.
 *  - Cabeçalhos de resposta só são totalmente legíveis para o MESMO domínio. Para
 *    a API (outro subdomínio) o CORS limita a leitura aos cabeçalhos simples —
 *    registre isso como "requer validação no servidor".
 *  - Alguns valores podem aparecer como "[BLOCKED: Sensitive key]": é o próprio
 *    navegador/extensão protegendo tokens. Não é erro — apenas confirme a
 *    existência da chave sem exfiltrar o valor.
 */

// ---------- SONDA 1: inventário do cliente (stack, storage, DOM, a11y) ----------
(() => {
  const q = (s) => [...document.querySelectorAll(s)];
  const out = {};
  out.url = location.href; out.origin = location.origin;
  out.isSecureContext = window.isSecureContext; out.protocol = location.protocol;
  out.cookies_js_visiveis = document.cookie ? document.cookie.split(';').map(c=>c.trim().split('=')[0]) : [];
  out.localStorage_keys = Object.keys(localStorage);
  out.sessionStorage_keys = Object.keys(sessionStorage);
  out.stack = {
    react: !!(window.React || [...document.querySelectorAll('*')].some(e=>Object.keys(e).some(k=>k.startsWith('__reactContainer')))),
    angular: !!document.querySelector('[ng-version]'),
    vue: !!window.Vue,
    jquery: window.jQuery ? window.jQuery.fn.jquery : false,
  };
  out.meta_csp = q('meta').map(m=>m.getAttribute('http-equiv')||m.name).filter(n=>/content-security/i.test(n||''));
  out.viewport = (q('meta[name=viewport]')[0]||{}).content || null;
  out.html_lang = document.documentElement.lang;
  out.title = document.title;
  // acessibilidade
  out.headings = {h1:q('h1').length,h2:q('h2').length,h3:q('h3').length};
  out.landmarks = {header:q('header,[role=banner]').length, nav:q('nav,[role=navigation]').length,
                   main:q('main,[role=main]').length, footer:q('footer,[role=contentinfo]').length};
  out.skip_link = q('a[href^="#"]').filter(a=>/pular|skip|conte/i.test(a.textContent||'')).length;
  const inputs = q('input,select,textarea').filter(i=>i.type!=='hidden');
  out.inputs_total = inputs.length;
  out.inputs_sem_label = inputs.filter(i=>{
    const has = i.id && document.querySelector(`label[for="${CSS.escape(i.id)}"]`);
    return !has && !i.getAttribute('aria-label') && !i.getAttribute('aria-labelledby') && !i.closest('label');
  }).length;
  out.img_sem_alt = q('img').filter(i=>!i.hasAttribute('alt')).length;
  const clicks = q('button,a,[role=button]');
  out.clickables = clicks.length;
  out.clickables_sem_nome = clicks.filter(el=>!(el.textContent||'').trim() && !el.getAttribute('aria-label') && !el.getAttribute('title') && !el.querySelector('img[alt]:not([alt=""])')).length;
  out.positive_tabindex = q('[tabindex]').filter(e=>parseInt(e.getAttribute('tabindex'))>0).length;
  // performance de navegação e recursos
  const nav = performance.getEntriesByType('navigation')[0];
  if (nav) out.nav = {ttfb:Math.round(nav.responseStart), dcl:Math.round(nav.domContentLoadedEventEnd), load:Math.round(nav.loadEventEnd)};
  const hosts={}; for (const r of performance.getEntriesByType('resource')){ try{const h=new URL(r.name).host; hosts[h]=(hosts[h]||0)+1;}catch(e){} }
  out.resource_hosts = Object.entries(hosts).sort((a,b)=>b[1]-a[1]).slice(0,25);
  return out;
})();

// ---------- SONDA 2: cabeçalhos de segurança do MESMO domínio (front-end) ----------
// Execute separadamente (usa await).
const readHeaders = async (url) => {
  const r = await fetch(url, {cache:'no-store'});
  const h={}; for (const [k,v] of r.headers.entries()) h[k]= v.length>160?v.slice(0,160)+'…':v;
  return {status:r.status, headers:h};
};
const root = await readHeaders(location.origin + '/');
const wanted = ['strict-transport-security','content-security-policy','x-frame-options',
  'x-content-type-options','referrer-policy','permissions-policy','cross-origin-opener-policy',
  'cache-control','server','x-powered-by','set-cookie'];
const resumo = {}; for (const w of wanted) resumo[w] = root.headers[w] || null;
({frontend_status: root.status, frontend_headers: root.headers, resumo_seguranca: resumo});

// ---------- SONDA 3: confirmar rotas fantasma (evitar falso positivo de arquivo exposto) ----------
// SPAs devolvem index.html (200) para qualquer rota. Antes de reportar ".env exposto",
// confirme que o caminho difere do fallback da SPA.
const get = async (u)=>{ const r=await fetch(u,{cache:'no-store'}); const t=await r.text(); return {status:r.status, head:t.slice(0,120).replace(/\s+/g,' ')}; };
const rnd = await get(location.origin + '/rota-inexistente-'+Date.now());
const alvos = ['/.env','/.git/config','/.well-known/security.txt','/robots.txt','/assets/.map'];
const res = {}; for (const a of alvos){ const x = await get(location.origin+a); res[a] = {status:x.status, igual_ao_fallback: x.head===rnd.head}; }
({fallback_head: rnd.head, alvos: res});

// ---------- SONDA 4: JWT — estrutura e ciclo de vida (sem expor o token) ----------
// Decodifica apenas o cabeçalho e as CHAVES das claims + expiração; não retorna o valor do token.
const tok = localStorage.getItem('access_token') || localStorage.getItem('token') || '';
let jwt = {presente: !!tok};
try {
  const [h,p] = tok.split('.');
  const alg = JSON.parse(atob(h)).alg;
  const claims = JSON.parse(atob(p.replace(/-/g,'+').replace(/_/g,'/')));
  jwt = {presente:true, alg, claims_keys:Object.keys(claims),
         exp: claims.exp? new Date(claims.exp*1000).toISOString():null,
         iat: claims.iat? new Date(claims.iat*1000).toISOString():null,
         vida_horas: (claims.exp&&claims.iat)? Math.round((claims.exp-claims.iat)/3600):null};
} catch(e){ jwt.erro = 'não é JWT decodificável'; }
jwt;
