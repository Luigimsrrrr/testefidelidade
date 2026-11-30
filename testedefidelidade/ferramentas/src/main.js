(() => {
  'use strict';
  const raiz = document.documentElement;
  const corpo = document.body;

  // Linha no topo ao rolar
  const topo = document.querySelector('.top');
  const aoRolar = () => topo.classList.toggle('rolou', window.scrollY > 8);
  window.addEventListener('scroll', aoRolar, { passive: true });
  aoRolar();

  // Menu do celular: fecha com Esc ou toque fora
  const menu = document.querySelector('.menu');
  document.addEventListener('click', e => { if (menu && !menu.contains(e.target)) menu.open = false; });
  document.addEventListener('keydown', e => { if (menu && e.key === 'Escape') menu.open = false; });

  // Revelação suave dos blocos
  const blocos = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    raiz.classList.add('js');
    const obs = new IntersectionObserver(itens => {
      itens.filter(i => i.isIntersecting).forEach((i, n) => {
        i.target.style.transitionDelay = `${n * 90}ms`;
        i.target.classList.add('visivel');
        obs.unobserve(i.target);
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    blocos.forEach(b => obs.observe(b));
  }

  /* ===== Medição (só funciona com ga4_id ou gtm_id e após consentimento) ===== */
  const ga4 = corpo.dataset.ga4 || '';
  const gtm = corpo.dataset.gtm || '';
  if (!ga4 && !gtm) return;

  const CHAVE = 'tf-consentimento';
  const ler = () => { try { return localStorage.getItem(CHAVE); } catch { return null; } };
  const gravar = v => { try { localStorage.setItem(CHAVE, v); } catch { /* sem armazenamento */ } };
  let ativo = false;

  const dispositivo = () => matchMedia('(max-width: 679px)').matches ? 'celular'
    : matchMedia('(max-width: 1023px)').matches ? 'tablet' : 'computador';

  // Origem da visita: parâmetro utm_source ou domínio de referência
  const origem = () => {
    let v = new URLSearchParams(location.search).get('utm_source');
    if (!v && document.referrer) {
      const host = new URL(document.referrer).hostname;
      if (host !== location.hostname) v = host;
    }
    try {
      if (v) sessionStorage.setItem('tf-origem', v);
      return sessionStorage.getItem('tf-origem') || 'direto';
    } catch { return v || 'direto'; }
  };

  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }

  const carregar = src => {
    const s = document.createElement('script');
    s.async = true; s.src = src; document.head.appendChild(s);
  };

  const iniciar = () => {
    if (ativo) return;
    ativo = true;
    gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
    if (gtm) { // Use GTM OU GA4 direto, para não contar em dobro
      window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js', origem_visita: origem(), tipo_dispositivo: dispositivo() });
      carregar(`https://www.googletagmanager.com/gtm.js?id=${encodeURIComponent(gtm)}`);
    } else {
      carregar(`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(ga4)}`);
      gtag('js', new Date());
      gtag('config', ga4, { allow_google_signals: false, allow_ad_personalization_signals: false });
    }
  };

  const enviar = (nome, dados) => {
    if (!ativo) return;
    if (gtm) window.dataLayer.push({ event: nome, ...dados });
    else gtag('event', nome, dados);
  };

  document.addEventListener('click', e => {
    const el = e.target.closest('[data-cta]');
    if (!el) return;
    const dados = {
      local_botao: el.dataset.cta,
      texto_botao: (el.getAttribute('aria-label') || el.textContent).trim(),
      pagina: location.pathname,
      origem_visita: ativo ? origem() : '',
      tipo_dispositivo: dispositivo()
    };
    enviar('clique_cta', dados);
    if (el.href && el.href.startsWith('https://wa.me/')) enviar('clique_whatsapp', dados);
  });

  const aviso = () => {
    if (document.querySelector('.consent')) return;
    const caixa = document.createElement('section');
    caixa.className = 'consent';
    caixa.setAttribute('aria-label', 'Aviso de cookies');
    caixa.innerHTML = `<p>Podemos usar cookies de medição para saber quais páginas ajudam mais? Eles só são ativados se você aceitar. <a href="${corpo.dataset.privacidade}">Política de privacidade</a>.</p><div><button type="button" data-v="nao">Recusar</button><button type="button" data-v="sim">Aceitar</button></div>`;
    caixa.addEventListener('click', e => {
      const v = e.target.dataset.v;
      if (!v) return;
      gravar(v);
      caixa.remove();
      if (v === 'sim') iniciar();
      else if (ativo) { // revogação: apaga cookies do GA e recarrega
        document.cookie.split(';').map(c => c.split('=')[0].trim()).filter(n => n.startsWith('_ga')).forEach(n => {
          const partes = location.hostname.split('.');
          document.cookie = `${n}=; Max-Age=0; path=/`;
          partes.forEach((_, i) => { document.cookie = `${n}=; Max-Age=0; path=/; domain=.${partes.slice(i).join('.')}`; });
        });
        location.reload();
      }
    });
    corpo.insertBefore(caixa, document.querySelector('.float'));
  };

  document.querySelectorAll('.cookie-pref').forEach(b => { b.hidden = false; b.addEventListener('click', aviso); });
  if (ler() === 'sim') iniciar();
  else if (ler() !== 'nao') aviso();
})();
