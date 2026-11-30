#!/usr/bin/env python3
"""Gera o site na raiz do repositório, a partir de config.json e conteudo/*.md (só biblioteca padrão).
Uso: python3 gerar.py            -> versão de produção
     python3 gerar.py --previa   -> links relativos, para prévia sem servidor na raiz
"""
import json, re, sys, html, hashlib, pathlib, datetime, urllib.parse
F = pathlib.Path(__file__).parent
PREVIA = '--previa' in sys.argv
OUT = pathlib.Path(sys.argv[sys.argv.index('--saida')+1]) if '--saida' in sys.argv else F.parent
C = json.loads((F/'config.json').read_text(encoding='utf-8'))
DOM = C['dominio'].rstrip('/')
MARCA = 'Teste de Fidelidade'
DATA = C['data_atualizacao']; DATA_BR = datetime.date.fromisoformat(DATA).strftime('%d/%m/%Y')
WA = f"https://wa.me/{C['whatsapp']}?text=" + urllib.parse.quote(C['mensagem'], safe='!')
ICONE = (F/'src'/'whatsapp-icone.txt').read_text().strip()
OGIMG = f'{DOM}/assets/img/teste-de-fidelidade-compartilhamento.jpg'
CSS = (F.parent/'assets'/'css'/'style.css').read_text(encoding='utf-8').strip()  # embutido: evita bloquear a renderização
MEDE = bool(C['ga4_id'] or C['gtm_id'])
e = html.escape

# ---------- conteúdo ----------
def ler(arq):
    cab, corpo = arq.read_text(encoding='utf-8').split('\n---\n', 1)
    d = dict(l.split(': ', 1) for l in cab.strip().splitlines()); d['md'] = corpo.strip(); return d
PAGS = {p['url']: p for p in map(ler, sorted((F/'conteudo').glob('*.md')))}
SERVICOS = ['teste-de-fidelidade-online','teste-de-fidelidade-namorado-namorada','teste-de-fidelidade-marido-esposa','como-funciona-teste-de-fidelidade']
ARTIGOS = ['blog/'+s for s in ['o-que-e-teste-de-fidelidade','como-contratar-teste-de-fidelidade','quanto-custa-teste-de-fidelidade','teste-de-fidelidade-funciona','suspeita-de-traicao','sinais-de-infidelidade','como-conversar-sobre-confianca','ciumes-inseguranca-desconfianca']]

# ---------- links ----------
class Pagina:
    def __init__(s, url, absoluto=False):
        s.url = url; s.abs = absoluto or not PREVIA
        s.base = '/' if s.abs else '' if url == '404' else '../'*(url.count('/')+1 if url else 0)
    def link(s, destino):
        alvo, _, frag = destino.strip('/').partition('#')
        h = s.base + (alvo + '/' if alvo else '')
        if PREVIA: h += 'index.html'
        return h + ('#'+frag if frag else '')
    def asset(s, caminho):
        v = ''
        if caminho.endswith(('.css','.js')) and not PREVIA:
            v = '?v=' + hashlib.md5((F.parent/'assets'/caminho).read_bytes()).hexdigest()[:8]
        return s.base + 'assets/' + caminho + v

def botao(texto, local, cls=''):
    return f'<a class="btn {cls}" href="{WA}" target="_blank" rel="noopener noreferrer" data-cta="{local}"><svg class="wa" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-wa"/></svg><span>{texto}</span></a>'

def inline(t, pg):
    t = e(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: f'<a href="{pg.link(m[2])}">{m[1]}</a>', t)

def markdown(md, pg):
    out = []
    for bloco in re.split(r'\n\s*\n|\n(?=#)|(?<=\n)(?=#)', md):
        ls = [l for l in bloco.strip().splitlines() if l.strip()]
        while ls:
            l = ls[0]
            if l.startswith('### '): out.append(f'<h3>{inline(l[4:],pg)}</h3>'); ls = ls[1:]; continue
            if l.startswith('## '): out.append(f'<h2>{inline(l[3:],pg)}</h2>'); ls = ls[1:]; continue
            tipo = 'q' if l.startswith('> ') else 't' if l.startswith('|') else 'ul' if l.startswith('- ') else 'ol' if re.match(r'\d+\. ',l) else 'p'
            regra = {'q':r'> ','t':r'\|','ul':r'- ','ol':r'\d+\. '}.get(tipo)
            n = 0
            while n < len(ls) and (re.match(regra, ls[n]) if regra else not re.match(r'(#|> |\||- |\d+\. )', ls[n])): n += 1
            g, ls = ls[:n], ls[n:]
            if tipo == 'q': out.append(f'<div class="answer"><p>{inline(" ".join(x[2:] for x in g),pg)}</p></div>')
            elif tipo == 't':
                rows = [[c.strip() for c in x.strip().strip('|').split('|')] for x in g]
                th = ''.join(f'<th scope="col">{inline(c,pg)}</th>' for c in rows[0])
                tb = ''.join('<tr>'+''.join(f'<td>{inline(c,pg)}</td>' for c in r)+'</tr>' for r in rows[1:])
                out.append(f'<div class="table"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
            elif tipo in ('ul','ol'):
                out.append(f'<{tipo}>'+''.join(f'<li>{inline(re.sub("^"+regra,"",x),pg)}</li>' for x in g)+f'</{tipo}>')
            else: out.append(f'<p>{inline(" ".join(g),pg)}</p>')
    return '\n'.join(out)

def texto_puro(md): return re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', md).replace('**','')

# ---------- dados estruturados ----------
ORG = {"@type":"Organization","@id":f"{DOM}/#organizacao","name":MARCA,"url":f"{DOM}/",
 "logo":{"@type":"ImageObject","url":f"{DOM}/assets/img/logo-teste-de-fidelidade.png","width":512,"height":512},
 "contactPoint":{"@type":"ContactPoint","contactType":"customer service","telephone":"+"+C['whatsapp'],"availableLanguage":"pt-BR"}}
SITE = {"@type":"WebSite","@id":f"{DOM}/#site","url":f"{DOM}/","name":MARCA,"inLanguage":"pt-BR","publisher":{"@id":ORG['@id']}}
def absurl(u): return f'{DOM}/{u}/' if u else f'{DOM}/'
def grafo(url, title, desc, trilha, extra=(), tipo='WebPage'):
    pagina = {"@type":tipo,"@id":absurl(url)+"#pagina","url":absurl(url),"name":title,"description":desc,"inLanguage":"pt-BR","isPartOf":{"@id":SITE['@id']}}
    g = [ORG, SITE, pagina]
    if trilha:
        pagina['breadcrumb'] = {"@id":absurl(url)+"#trilha"}
        g.append({"@type":"BreadcrumbList","@id":absurl(url)+"#trilha","itemListElement":[{"@type":"ListItem","position":i,"name":n,"item":absurl(u)} for i,(n,u) in enumerate(trilha,1)]})
    g += list(extra)
    return json.dumps({"@context":"https://schema.org","@graph":g}, ensure_ascii=False, separators=(',',':')).replace('<','\\u003c')
def servico(url, nome, desc):
    return {"@type":"Service","@id":absurl(url)+"#servico","name":nome,"serviceType":"Teste de fidelidade","description":desc,"url":absurl(url),"provider":{"@id":ORG['@id']}}

# ---------- layout ----------
SPRITE = f'<svg xmlns="http://www.w3.org/2000/svg" class="sprite" aria-hidden="true"><symbol id="i-wa" viewBox="0 0 24 24"><path fill="currentColor" d="{ICONE}"/></symbol></svg>'
LOGO = '<svg viewBox="0 0 40 28" aria-hidden="true"><circle cx="14" cy="14" r="11" fill="none" stroke="#35141f" stroke-width="2.6"/><circle cx="26" cy="14" r="11" fill="none" stroke="#d4567c" stroke-width="2.6"/></svg><span>Teste de <b>Fidelidade</b></span>'
NAV = [('como-funciona-teste-de-fidelidade','Como funciona'),('teste-de-fidelidade-online','Teste online'),('perguntas-frequentes','Dúvidas'),('blog','Blog')]

def layout(url, title, desc, corpo, ld='', robots='index, follow, max-image-preview:large', og='website', absoluto=False):
    pg = Pagina(url, absoluto)
    corpo = corpo(pg) if callable(corpo) else corpo
    def nav(itens): return ''.join(f'<a href="{pg.link(u)}"{" aria-current=\"page\"" if u==url else ""}>{n}</a>' for u,n in itens)
    canon = '' if 'noindex' in robots else f'<link rel="canonical" href="{absurl(url)}">\n<meta property="og:url" content="{absurl(url)}">\n'
    gsc = f'<meta name="google-site-verification" content="{e(C["google_site_verification"])}">\n' if C['google_site_verification'] and not url else ''
    art = f'<meta property="article:modified_time" content="{DATA}">\n' if og=='article' else ''
    pre = f'\n<link rel="preload" href="{pg.asset("img/teste-de-fidelidade-aliancas-lupa.svg")}" as="image">' if url=='' else ''
    pre_it = f'\n<link rel="preload" href="{pg.asset("fonts/lora-italic.woff2")}" as="font" type="font/woff2" crossorigin>' if url=='' else ''
    ldtag = f'<script type="application/ld+json">{ld}</script>\n' if ld else ''
    pref = '<li><button type="button" class="cookie-pref" hidden>Preferências de cookies</button></li>' if MEDE else ''
    menu = ''.join(f'<li><a href="{pg.link(u)}">{n}</a></li>' for u,n in [('teste-de-fidelidade-namorado-namorada','Para namoro'),('teste-de-fidelidade-marido-esposa','Para casamento')])
    menu = ''.join(f'<li><a href="{pg.link(u)}">{n}</a></li>' for u,n in NAV) + menu
    doc = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{robots}">
{canon}{gsc}<meta name="theme-color" content="#fff3f6">
<meta property="og:type" content="{og}">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="{MARCA}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{OGIMG}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Duas alianças entrelaçadas e uma lupa sobre fundo rosa claro">
{art}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{OGIMG}">
<link rel="icon" href="{pg.asset("img/favicon-48.png")}" sizes="48x48" type="image/png">
<link rel="icon" href="{pg.asset("img/favicon.svg")}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{pg.asset("img/apple-touch-icon.png")}">
<link rel="preload" href="{pg.asset("fonts/dmsans.woff2")}" as="font" type="font/woff2" crossorigin>{pre_it}{pre}
<style>{CSS.replace("../fonts/", pg.base+"assets/fonts/")}</style>
<script src="{pg.asset("js/main.js")}" defer></script>
{ldtag}</head>
<body data-ga4="{e(C['ga4_id'])}" data-gtm="{e(C['gtm_id'])}" data-privacidade="{pg.link('politica-de-privacidade')}">
{SPRITE}
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="{pg.link('')}">{LOGO}</a>
    <nav aria-label="Principal">{nav(NAV)}</nav>
    <details class="menu"><summary>Menu</summary><ul>{menu}</ul></details>
    <a class="btn btn-sm" href="{WA}" target="_blank" rel="noopener noreferrer" aria-label="Falar pelo WhatsApp" data-cta="topo"><svg class="wa" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-wa"/></svg><span>WhatsApp</span></a>
  </div>
</header>
<main id="conteudo">
{corpo}
</main>
<footer class="foot">
  <div class="wrap foot-grid">
    <div>
      <a class="brand" href="{pg.link('')}">{LOGO}</a>
      <p>Informação e orientação sobre o serviço de teste de fidelidade, com atendimento discreto.</p>
    </div>
    <div>
      <h2>Serviço</h2>
      <ul>{"".join(f'<li><a href="{pg.link(u)}">{n}</a></li>' for u,n in [('teste-de-fidelidade-online','Teste de fidelidade online'),('teste-de-fidelidade-namorado-namorada','Teste para namorado(a)'),('teste-de-fidelidade-marido-esposa','Teste para marido ou esposa'),('como-funciona-teste-de-fidelidade','Como funciona'),('perguntas-frequentes','Perguntas frequentes'),('blog','Blog')])}</ul>
    </div>
    <div>
      <h2>Contato</h2>
      <ul>
        <li><a href="{WA}" target="_blank" rel="noopener noreferrer" data-cta="rodape">WhatsApp: {C['whatsapp_exibicao']}</a></li>
        <li><a href="{pg.link('politica-de-privacidade')}">Política de privacidade</a></li>
        <li><a href="{pg.link('termos-de-uso')}">Termos de uso</a></li>{pref}
      </ul>
    </div>
  </div>
  <div class="wrap legal">
    <p>Este serviço respeita a privacidade das pessoas e a legislação aplicável, incluindo a Lei Geral de Proteção de Dados (Lei nº 13.709/2018).</p>
    <p>© {DATA[:4]} {MARCA}.</p>
  </div>
</footer>
<a class="float" href="{WA}" target="_blank" rel="noopener noreferrer" aria-label="Falar pelo WhatsApp" data-cta="flutuante"><svg class="wa" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-wa"/></svg></a>
</body>
</html>
'''
    arq = OUT/(url or '.')/'index.html' if url != '404' else OUT/'404.html'
    arq.parent.mkdir(parents=True, exist_ok=True); arq.write_text(doc, encoding='utf-8')

def trilha_html(pg, trilha):
    li = ''.join(f'<li><a href="{pg.link(u)}">{n}</a></li>' for n,u in trilha[:-1]) + f'<li aria-current="page">{trilha[-1][0]}</li>'
    return f'<nav class="crumbs" aria-label="Você está em"><ol>{li}</ol></nav>'

def cartoes(pg, urls, nivel='h3', cls=''):
    return f'<ul class="links {cls}">' + ''.join(f'<li><a class="card" href="{pg.link(u)}"><{nivel}>{e(PAGS[u]["h1"])}</{nivel}><p>{e(PAGS[u]["resumo"])}</p><span aria-hidden="true">Ler conteúdo →</span></a></li>' for u in urls) + '</ul>'

# ---------- páginas de conteúdo ----------
CTAS = {'servico':('Quer tirar dúvidas sobre o seu caso?','Falar com um especialista'),
        'faq':('Sua pergunta não está aqui?','Consultar atendimento pelo WhatsApp'),
        'artigo':('Quer entender o serviço antes de decidir?','Quero saber mais sobre o teste')}
RELACIONADOS = {
 'teste-de-fidelidade-online':['como-funciona-teste-de-fidelidade','blog/como-contratar-teste-de-fidelidade'],
 'teste-de-fidelidade-namorado-namorada':['blog/como-conversar-sobre-confianca','blog/ciumes-inseguranca-desconfianca'],
 'teste-de-fidelidade-marido-esposa':['blog/suspeita-de-traicao','blog/sinais-de-infidelidade'],
 'como-funciona-teste-de-fidelidade':['blog/quanto-custa-teste-de-fidelidade','perguntas-frequentes'],
 'perguntas-frequentes':['como-funciona-teste-de-fidelidade','blog/o-que-e-teste-de-fidelidade'],
}
def relacionados(u):
    if u in RELACIONADOS: return RELACIONADOS[u]
    i = ARTIGOS.index(u); return [ARTIGOS[(i+1)%len(ARTIGOS)], 'como-funciona-teste-de-fidelidade']

for url, p in PAGS.items():
    art = p['tipo']=='artigo'
    trilha = [('Início','')] + ([('Blog','blog')] if art else []) + [(p['crumb'],url)]
    extra = []
    tipo = 'WebPage'
    if p['tipo']=='servico': extra.append(servico(url, p['h1'], p['desc']))
    if art: extra.append({"@type":"BlogPosting","@id":absurl(url)+"#artigo","headline":p['h1'],"description":p['desc'],"image":OGIMG,"datePublished":DATA,"dateModified":DATA,"inLanguage":"pt-BR","author":{"@id":ORG['@id']},"publisher":{"@id":ORG['@id']},"mainEntityOfPage":{"@id":absurl(url)+"#pagina"}})
    if p['tipo']=='faq':
        tipo = 'FAQPage'
    ld_extra = extra
    def corpo(pg, p=p, url=url, trilha=trilha, art=art):
        meta = f'<p class="date">Por Equipe {MARCA} · Atualizado em <time datetime="{DATA}">{DATA_BR}</time></p>' if art else ''
        t, b = CTAS[p['tipo']]
        return f'''<article class="doc wrap">{trilha_html(pg, trilha)}<h1>{e(p['h1'])}</h1>{meta}
{markdown(p['md'], pg)}
<aside class="inline-cta"><h2>{t}</h2>{botao(b, 'conteudo')}</aside>
<h2>Continue por aqui</h2>{cartoes(pg, relacionados(url))}</article>'''
    ld = grafo(url, p['title'], p['desc'], trilha, ld_extra, tipo)
    if p['tipo']=='faq':
        qs = re.findall(r'^### (.+)\n((?:(?!#).*\n?)+)', p['md'], re.M)
        d = json.loads(ld)
        d['@graph'][2]['mainEntity'] = [{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":texto_puro(a).strip()}} for q,a in qs]
        ld = json.dumps(d, ensure_ascii=False, separators=(',',':'))
    layout(url, p['title'], p['desc'], corpo, ld, og='article' if art else 'website')

# ---------- blog ----------
t, d = 'Blog sobre Fidelidade, Confiança e Relacionamentos', 'Artigos sobre teste de fidelidade, sinais de infidelidade, suspeita de traição, ciúmes e como conversar sobre confiança no relacionamento.'
tr = [('Início',''),('Blog','blog')]
layout('blog', t, d, lambda pg: f'''<div class="wrap">{trilha_html(pg,tr)}</div>
<section class="sec"><div class="wrap"><header class="head"><h1>Blog: fidelidade e confiança no relacionamento</h1><p>Conteúdo para entender a dúvida, o serviço e as alternativas.</p></header>
{cartoes(pg, ARTIGOS, 'h2', 'links-3')}
<div class="head" style="margin:56px 0 24px"><h2>Guias principais</h2></div>{cartoes(pg, ['como-funciona-teste-de-fidelidade','perguntas-frequentes'])}
<div class="center">{botao('Consultar atendimento pelo WhatsApp','blog','')}</div></div></section>''',
 grafo('blog', t, d, tr, tipo='CollectionPage'))

# ---------- início ----------
def ico(d): return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
H = json.loads((F/'src'/'home.json').read_text(encoding='utf-8'))
def home(pg):
    steps = ''.join(f'<li class="step reveal"><span class="num" aria-hidden="true">{n}</span><h3>{t}</h3><p>{x}</p></li>' for n,t,x in H['passos'])
    cards = ''.join(f'<li class="card reveal">{ico(i)}<h3>{t}</h3><p>{x}</p></li>' for t,x,i in H['beneficios'])
    faq = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in H['duvidas'])
    return f'''<section class="hero" id="inicio">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="tag">Teste de fidelidade · atendimento pelo WhatsApp</p>
      <h1>Você tem dúvidas sobre a <em>fidelidade</em> do seu parceiro(a)?</h1>
      <p class="lead">Descubra como funciona um teste de fidelidade e tenha mais clareza antes de tomar qualquer decisão.</p>
      {botao('QUERO SABER MAIS SOBRE O TESTE','hero','btn-lg pulse')}
    </div>
    <figure class="art"><img src="{pg.asset('img/teste-de-fidelidade-aliancas-lupa.svg')}" width="560" height="520" alt="Teste de fidelidade: duas alianças entrelaçadas observadas por uma lupa" fetchpriority="high"></figure>
  </div>
</section>
<section class="sec" id="o-que-e" aria-labelledby="t-oque"><div class="wrap prose reveal">
  <header class="head"><h2 id="t-oque">Serviço de teste de fidelidade: o que é</h2></header>
  <p>O teste de fidelidade é um serviço para observar como uma pessoa comprometida reage a uma situação ou abordagem combinada. Ele ajuda a esclarecer um ponto específico, mas não mede sentimentos, não prova o passado e não garante o futuro.</p>
  <p>Antes de contratar um teste de fidelidade, você conversa com a equipe, conhece as possibilidades e os limites e decide se deseja prosseguir. Leia <a href="{pg.link('blog/o-que-e-teste-de-fidelidade')}">a explicação completa sobre o que é o teste</a>.</p>
</div></section>
<section class="sec sec-alt" id="como-funciona" aria-labelledby="t-como"><div class="wrap">
  <header class="head reveal"><h2 id="t-como">Como funciona o teste de fidelidade</h2><p>Três passos simples, no seu tempo.</p></header>
  <ol class="steps">{steps}</ol>
  <div class="center reveal">{botao('ENTENDER COMO FUNCIONA','como_funciona','btn-ghost')}<p class="micro"><a href="{pg.link('como-funciona-teste-de-fidelidade')}">Ver as etapas em detalhes</a></p></div>
</div></section>
<section class="sec" id="para-quem" aria-labelledby="t-quem"><div class="wrap">
  <header class="head reveal"><h2 id="t-quem">Para cada situação, uma orientação</h2><p>Escolha o conteúdo mais próximo da sua dúvida.</p></header>
  {cartoes(pg, SERVICOS[:3], 'h3', 'links-3')}
</div></section>
<section class="sec sec-alt" id="beneficios" aria-labelledby="t-ben"><div class="wrap">
  <header class="head reveal"><h2 id="t-ben">O que esperar do atendimento</h2><p>Clareza e respeito antes de qualquer decisão.</p></header>
  <ul class="cards">{cards}</ul>
  <p class="note reveal">Não prometemos resultados. O objetivo da conversa é explicar o serviço para que você decida com informação.</p>
</div></section>
<section class="sec" aria-labelledby="t-faq"><div class="wrap">
  <header class="head reveal"><h2 id="t-faq">Dúvidas rápidas</h2></header>
  <div class="faq-home">{faq}</div>
  <p class="note"><a href="{pg.link('perguntas-frequentes')}">Ver todas as perguntas sobre teste de fidelidade</a></p>
</div></section>
<section class="sec sec-alt" aria-labelledby="t-blog"><div class="wrap">
  <header class="head reveal"><h2 id="t-blog">Antes de decidir, informe-se</h2></header>
  {cartoes(pg, ['blog/sinais-de-infidelidade','blog/suspeita-de-traicao','blog/como-conversar-sobre-confianca'], 'h3', 'links-3')}
  <p class="note"><a href="{pg.link('blog')}">Ver todos os artigos do blog</a></p>
</div></section>
<section class="cta" aria-labelledby="t-cta"><div class="wrap"><div class="cta-box reveal">
  <h2 id="t-cta">Não tome decisões baseadas apenas em dúvidas.</h2>
  <p>Converse com nossa equipe e entenda como funciona o teste de fidelidade.</p>
  {botao('CONSULTAR ATENDIMENTO PELO WHATSAPP','chamada_final','btn-white btn-lg')}
</div></div></section>'''
t, d = H['title'], H['desc']
layout('', t, d, home, grafo('', t, d, None, [servico('', MARCA, d)]))

# ---------- páginas legais e 404 ----------
for url, L in json.loads((F/'src'/'legais.json').read_text(encoding='utf-8')).items():
    if url=='politica-de-privacidade' and MEDE:
        L['secoes'][0][1] = L['secoes'][0][1].replace('<!--medicao-->','<p>Com o seu consentimento, usamos ferramentas do Google (Analytics ou Tag Manager) para medir páginas acessadas, origem da visita, tipo de dispositivo e cliques nos botões, por meio de cookies. A base legal é o consentimento, que pode ser recusado ou retirado em “Preferências de cookies”, no rodapé. O Google pode tratar dados fora do Brasil.</p>')
    else:
        L['secoes'][0][1] = L['secoes'][0][1].replace('<!--medicao-->','<p>Atualmente não usamos cookies de publicidade nem ferramentas de análise de visitantes.</p>')
    tr = [('Início',''),(L['h1'],url)]
    def corpo(pg, L=L, tr=tr):
        s = ''.join(f'<h2>{i}. {a}</h2>{b}' for i,(a,b) in enumerate(L['secoes'],1))
        txt = L['intro'] + s
        return f'<article class="doc wrap">{trilha_html(pg,tr)}<h1>{L["h1"]}</h1><p class="date">Última atualização: {DATA_BR}</p>{txt}</article>'
    layout(url, L['title'], L['desc'], corpo, grafo(url, L['title'], L['desc'], tr))
layout('404', 'Página não encontrada | Teste de Fidelidade', 'A página procurada não existe.', lambda pg: f'''<article class="doc wrap"><h1>Página não encontrada</h1><p>O endereço pode ter mudado. Escolha um caminho abaixo.</p><ul><li><a href="{pg.link('')}">Página inicial</a></li><li><a href="{pg.link('como-funciona-teste-de-fidelidade')}">Como funciona o teste de fidelidade</a></li><li><a href="{pg.link('blog')}">Blog</a></li></ul><div class="inline-cta">{botao('Consultar atendimento pelo WhatsApp','erro_404')}</div></article>''', robots='noindex, follow', absoluto=not PREVIA)

# ---------- arquivos técnicos ----------
URLS = [''] + SERVICOS + ['perguntas-frequentes','blog'] + ARTIGOS + ['politica-de-privacidade','termos-de-uso']
(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{absurl(u)}</loc><lastmod>{DATA}</lastmod></url>\n' for u in URLS) + '</urlset>\n', encoding='utf-8')
(OUT/'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {DOM}/sitemap.xml\n', encoding='utf-8')
R = [('/politica-de-privacidade.html','/politica-de-privacidade/'),('/termos-de-uso.html','/termos-de-uso/'),('/teste-de-fidelidade','/'),
 ('/teste-de-fidelidade-para-namorado','/teste-de-fidelidade-namorado-namorada/'),('/teste-de-fidelidade-para-namorada','/teste-de-fidelidade-namorado-namorada/'),
 ('/teste-de-fidelidade-para-marido','/teste-de-fidelidade-marido-esposa/'),('/teste-de-fidelidade-para-esposa','/teste-de-fidelidade-marido-esposa/'),
 ('/blog/como-funciona-teste-de-fidelidade','/como-funciona-teste-de-fidelidade/'),('/blog/perguntas-frequentes','/perguntas-frequentes/')]
host = urllib.parse.urlparse(DOM).netloc
alt = host[4:] if host.startswith('www.') else 'www.'+host
(OUT/'.htaccess').write_text(f'''# Apache / cPanel / Hostinger
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html
<IfModule mod_rewrite.c>
RewriteEngine On
# um único endereço: https://{host}
RewriteCond %{{HTTP_HOST}} ^{re.escape(alt)}$ [NC]
RewriteRule ^(.*)$ https://{host}/$1 [R=301,L]
RewriteCond %{{HTTPS}} !=on
RewriteCond %{{HTTP:X-Forwarded-Proto}} !https
RewriteRule ^(.*)$ https://{host}/$1 [R=301,L]
# /pasta/index.html -> /pasta/
RewriteCond %{{THE_REQUEST}} \\s/(.*/)?index\\.html[\\s?]
RewriteRule ^(.*/)?index\\.html$ https://{host}/$1 [R=301,L]
# endereços antigos e variações
''' + ''.join(f'RewriteRule ^{re.escape(a.strip("/"))}/?$ https://{host}{b} [R=301,L]\n' for a,b in R) + '''</IfModule>
AddType font/woff2 .woff2
<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css application/javascript text/javascript image/svg+xml application/xml text/plain
</IfModule>
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType text/html "access plus 0 seconds"
ExpiresByType text/css "access plus 1 year"
ExpiresByType application/javascript "access plus 1 year"
ExpiresByType text/javascript "access plus 1 year"
ExpiresByType font/woff2 "access plus 1 year"
ExpiresByType image/svg+xml "access plus 1 month"
ExpiresByType image/png "access plus 1 month"
ExpiresByType image/jpeg "access plus 1 month"
</IfModule>
<IfModule mod_headers.c>
Header set X-Content-Type-Options "nosniff"
Header set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>
''', encoding='utf-8')
(OUT/'_redirects').write_text(''.join(f'{a}  {b}  301\n' for a,b in R), encoding='utf-8')
(OUT/'_headers').write_text('/assets/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n/assets/css/*\n  Cache-Control: public, max-age=31536000, immutable\n/assets/js/*\n  Cache-Control: public, max-age=31536000, immutable\n/assets/img/*\n  Cache-Control: public, max-age=2592000\n', encoding='utf-8')
(OUT/'vercel.json').write_text(json.dumps({"trailingSlash":True,"redirects":[{"source":a,"destination":b,"statusCode":301} for a,b in R]}, indent=2), encoding='utf-8')
print(f'{len(URLS)} páginas indexáveis geradas em {OUT}')
if 'SEU-DOMINIO' in DOM: print('ATENÇÃO: preencha "dominio" em config.json e gere novamente antes de publicar.')
