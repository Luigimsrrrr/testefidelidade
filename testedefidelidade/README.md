# Teste de Fidelidade

Site estático (HTML, CSS e JavaScript). A página inicial é o `index.html` da raiz.

## Antes de publicar

1. Preencha `dominio` em `ferramentas/config.json` (com `https://`, sem barra no fim).
2. Preencha os campos entre colchetes em `ferramentas/src/legais.json`.
3. Rode `python3 ferramentas/gerar.py` e envie as alterações para o repositório.

## Publicação

O site precisa ficar na raiz de um endereço: domínio próprio, repositório
`usuario.github.io`, Vercel ou Netlify. Em `usuario.github.io/nome-do-repositorio`
os links e as imagens não funcionam.

O GitHub Pages ignora `.htaccess`, `_redirects`, `_headers` e `vercel.json`.

## Testar no computador

    python3 -m http.server 8000

Acesse http://localhost:8000

## Edição

- Textos: `ferramentas/conteudo/`
- Configurações: `ferramentas/config.json`
- Para gerar as páginas depois de editar: `python3 ferramentas/gerar.py`
- Estilo e script publicados: `assets/css/style.css` (minificado) e `assets/js/main.js` (minificado);
  as versões legíveis estão em `ferramentas/src/` e não são copiadas automaticamente.
