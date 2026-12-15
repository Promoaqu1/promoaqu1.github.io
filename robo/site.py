"""Gera o site estático (pasta docs/) a partir da lista de ofertas."""

import datetime as dt
import html
import json
import os
import re
import unicodedata

from .selecao import desconto_pct, resumo_historico

CSS = """
:root{--cor:#ff5a1f;--cor2:#d94000;--fundo:#f6f6f4;--card:#fff;--txt:#1b1b1b;--suave:#6b6b6b;--verde:#0a7d3b;--borda:#e6e6e1}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--fundo);color:var(--txt);line-height:1.4}
a{color:inherit}.wrap{max-width:1120px;margin:0 auto;padding:0 16px}
.aviso{background:#1b1b1b;color:#f1f1f1;font-size:13px;padding:8px 0;text-align:center}
.exemplo{background:#fff3cd;color:#664d03;font-size:14px;padding:10px 0;text-align:center;font-weight:600}
header.topo{background:#fff;border-bottom:1px solid var(--borda);position:sticky;top:0;z-index:5}
.topo .wrap{display:flex;gap:12px;align-items:center;padding-top:12px;padding-bottom:12px;flex-wrap:wrap}
.logo{font-weight:800;font-size:22px;color:var(--cor);text-decoration:none;letter-spacing:-.5px}
.busca{flex:1;min-width:200px}.busca input{width:100%;padding:11px 14px;border:1px solid var(--borda);border-radius:999px;font-size:16px;background:var(--fundo)}
.links a{margin-left:14px;font-size:14px;color:var(--suave);text-decoration:none}
.filtros{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:18px 0 6px}
.chip{border:1px solid var(--borda);background:#fff;border-radius:999px;padding:6px 12px;font-size:14px;cursor:pointer}
.chip.on{background:var(--cor);border-color:var(--cor);color:#fff}
.mais{display:block;margin:22px auto;padding:12px 28px;border:0;border-radius:10px;background:var(--cor);color:#fff;font-size:16px;cursor:pointer}
#loja{max-width:260px}
select{padding:8px 10px;border-radius:8px;border:1px solid var(--borda);font-size:14px;background:#fff;margin-left:auto}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px;margin:14px 0 40px}
.card{background:var(--card);border:1px solid var(--borda);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;position:relative}
.card .foto{display:block;position:relative;background:#eceff3;aspect-ratio:4/3;overflow:hidden}.card .foto::after{content:'Sem foto';position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#8a94a3;font-size:14px}.card img{position:relative;z-index:1;background:#fff;width:100%;height:100%;object-fit:contain;padding:10px}
.card .corpo{padding:12px 14px 14px;display:flex;flex-direction:column;gap:6px;flex:1}
.loja{font-size:12px;color:var(--suave);text-transform:uppercase;letter-spacing:.4px}
.nome{font-size:15px;font-weight:600;text-decoration:none;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.antigo{font-size:13px;color:var(--suave);text-decoration:line-through}.preco{font-size:24px;font-weight:800}
.selo{position:absolute;top:10px;left:10px;background:var(--cor);color:#fff;font-weight:800;font-size:13px;padding:4px 8px;border-radius:8px}
.selo2{display:inline-block;background:#e7f6ec;color:var(--verde);font-weight:700;font-size:12px;padding:3px 8px;border-radius:6px}
.btn{display:block;text-align:center;background:var(--cor);color:#fff;font-weight:700;text-decoration:none;padding:11px 14px;border-radius:10px;margin-top:auto}
.btn:hover{background:var(--cor2)}.vazio{padding:40px 0;color:var(--suave);text-align:center}
.produto{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px;margin:24px 0 40px;background:#fff;border:1px solid var(--borda);border-radius:16px;padding:22px}
.produto img{width:100%;max-height:420px;object-fit:contain}.produto h1{font-size:24px;margin:6px 0 10px}
.produto .preco{font-size:34px}.nota{font-size:13px;color:var(--suave);margin-top:12px}
.migalha{font-size:14px;margin:16px 0 0;color:var(--suave)}.migalha a{color:var(--suave)}
.texto{background:#fff;border:1px solid var(--borda);border-radius:16px;padding:22px;margin:24px 0 40px;max-width:760px}
footer{background:#fff;border-top:1px solid var(--borda);padding:22px 0;font-size:13px;color:var(--suave)}
@media(max-width:720px){.produto{grid-template-columns:1fr}.links{display:none}}
"""

JS = """
(function(){
var cards=[].slice.call(document.querySelectorAll('.card'));
if(!cards.length)return;
var q=document.getElementById('q'),ord=document.getElementById('ord'),loja=document.getElementById('loja'),vazio=document.getElementById('vazio');
var grade=document.getElementById('grade'),mais=document.getElementById('mais');
var PASSO=60,limite=PASSO;
function norm(s){return (s||'').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')}
function aplicar(zerar){
 if(zerar)limite=PASSO;
 var t=norm(q?q.value:''),m=loja?loja.value:'',n=0,vis=0;
 cards.forEach(function(c){
  var ok=(!t||c.dataset.nome.indexOf(t)>-1)&&(!m||c.dataset.marca===m);
  if(ok){n++;if(vis<limite){c.style.display='';vis++;}else{c.style.display='none';}}
  else{c.style.display='none';}
 });
 vazio.style.display=n?'none':'block';
 if(mais){mais.style.display=n>vis?'block':'none';mais.textContent='Ver mais ofertas ('+(n-vis)+' restantes)';}
}
function ordenar(){
 var k=ord.value,arr=cards.slice();
 arr.sort(function(a,b){
  if(k==='menor')return a.dataset.preco-b.dataset.preco;
  if(k==='maior')return b.dataset.preco-a.dataset.preco;
  return a.dataset.ordem-b.dataset.ordem;
 });
 arr.forEach(function(c){grade.appendChild(c)});
 aplicar(true);
}
if(q)q.addEventListener('input',function(){aplicar(true)});
if(loja)loja.addEventListener('change',function(){aplicar(true)});
if(ord)ord.addEventListener('change',ordenar);
if(mais)mais.addEventListener('click',function(){limite+=PASSO;aplicar(false)});
aplicar(true);
})();
"""


def e(texto):
    return html.escape(str(texto if texto is not None else ""), quote=True)


def dinheiro(centavos):
    valor = f"{centavos / 100:,.2f}"
    return "R$ " + valor.replace(",", "X").replace(".", ",").replace("X", ".")


def slug(texto, max_len=60):
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:max_len].strip("-") or "produto"


def caminho_produto(p):
    return f"produto/{slug(p['nome'])}-{slug(p['id'], 20)}.html"


def _escrever(pasta, rel, conteudo):
    destino = os.path.join(pasta, rel)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "w", encoding="utf-8") as f:
        f.write(conteudo)


def _pagina(cfg, titulo, descricao, corpo, rel, exemplo, extra_head="", raiz=""):
    nome = cfg["site_nome"]
    url_base = cfg["site_url"].rstrip("/")
    aviso = f'<div class="aviso">{e(cfg["aviso_publicidade"])}</div>'
    faixa_exemplo = (
        '<div class="exemplo">MODO DE EXEMPLO: produtos, preços e lojas abaixo são fictícios, '
        "só para você ver como o site fica.</div>"
        if exemplo
        else ""
    )
    robots = '<meta name="robots" content="noindex,nofollow">' if exemplo else ""
    canonical = f'<link rel="canonical" href="{e(url_base + "/" + rel)}">' if not exemplo else ""
    contato = ""
    if cfg.get("telegram_link_canal"):
        contato += f' <a href="{e(cfg["telegram_link_canal"])}" rel="noopener">Telegram</a>'
    if cfg.get("tiktok_link"):
        contato += f' <a href="{e(cfg["tiktok_link"])}" rel="noopener">TikTok</a>'
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
{robots}{canonical}{extra_head}
<style>{CSS}</style></head><body>
{aviso}{faixa_exemplo}
<header class="topo"><div class="wrap">
<a class="logo" href="{raiz}index.html">{e(nome)}</a>
<div class="busca">{'<input id="q" type="search" placeholder="Buscar produto ou loja..." aria-label="Buscar">' if rel == "index.html" else ''}</div>
<nav class="links"><a href="{raiz}sobre.html">Como funciona</a>{contato}</nav>
</div></header>
{corpo}
<footer><div class="wrap">
<p>{e(cfg["aviso_publicidade"])} Preços, estoque e condições são das lojas e podem mudar sem aviso; confira sempre na página da loja antes de comprar.</p>
<p>&copy; {dt.date.today().year} {e(nome)}.</p>
</div></footer>
</body></html>"""


def _card(p, ordem, historico, raiz=""):
    d = desconto_pct(p)
    _, _, e_menor = resumo_historico(historico, p)
    selo = f'<span class="selo">-{d}%</span>' if d else ""
    antigo = f'<div class="antigo">{dinheiro(p["preco_lista"])}</div>' if p.get("preco_lista") else ""
    menor = '<span class="selo2">Menor preço que vimos</span>' if e_menor else ""
    pagina = raiz + caminho_produto(p)
    foto = (
        f'<img src="{e(p["imagem"])}" alt="{e(p["nome"])}" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.display=\'none\'">'
        if p.get("imagem")
        else ""
    )
    return f"""<article class="card" data-nome="{e(slug(p['nome']).replace('-', ' '))}" data-marca="{e(p['marca_nome'])}" data-preco="{p['preco']}" data-ordem="{ordem}">
{selo}<a class="foto" href="{pagina}">{foto}</a>
<div class="corpo"><div class="loja">{e(p['marca_nome'])}</div>
<a class="nome" href="{pagina}">{e(p['nome'])}</a>
{antigo}<div class="preco">{dinheiro(p['preco'])}</div>{menor}
<a class="btn" href="{e(p.get('link') or '#')}" target="_blank" rel="sponsored nofollow noopener">Ver na loja</a>
</div></article>"""


def _pagina_inicial(cfg, produtos, historico, exemplo):
    marcas = sorted({p["marca_nome"] for p in produtos})
    chips = '<select id="loja" aria-label="Loja"><option value="">Todas as lojas</option>' + "".join(
        f'<option value="{e(m)}">{e(m)}</option>' for m in marcas
    ) + "</select>"
    cartoes = "\n".join(_card(p, i, historico) for i, p in enumerate(produtos))
    agora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    corpo = f"""<main class="wrap">
<div class="filtros">{chips}
<select id="ord" aria-label="Ordenar"><option value="desc">Maiores descontos</option><option value="menor">Menor preço</option><option value="maior">Maior preço</option></select></div>
<p class="nota">Atualizado em {agora} (horário de Brasília). Os links abaixo são de afiliado.</p>
<div class="grade" id="grade">{cartoes}</div>
<p class="vazio" id="vazio" style="display:none">Nenhuma oferta encontrada para essa busca.</p>
<button class="mais" id="mais" type="button" style="display:none">Ver mais ofertas</button>
</main><script>{JS}</script>"""
    return _pagina(
        cfg, f"{cfg['site_nome']}: ofertas e promoções do dia", cfg["site_descricao"],
        corpo, "index.html", exemplo,
    )


def _pagina_produto(cfg, p, historico, exemplo):
    d = desconto_pct(p)
    menor, n, e_menor = resumo_historico(historico, p)
    antigo = f'<div class="antigo">De {dinheiro(p["preco_lista"])} &nbsp; <strong>-{d}%</strong></div>' if p.get("preco_lista") else ""
    hist = ""
    if n >= 3:
        hist = f'<p class="nota">Menor preço que registramos neste site: {dinheiro(menor)} (em {n} verificações).</p>'
        if e_menor:
            hist = '<p><span class="selo2">Menor preço que vimos</span></p>' + hist
    descricao = f"<p>{e(p['descricao'])}</p>" if p.get("descricao") else ""
    foto = f'<img src="{e(p["imagem"])}" alt="{e(p["nome"])}" referrerpolicy="no-referrer" onerror="this.style.display=\'none\'">' if p.get("imagem") else ""
    rel = caminho_produto(p)
    url_base = cfg["site_url"].rstrip("/")
    ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": p["nome"],
        "description": p.get("descricao") or p["nome"],
        "offers": {
            "@type": "Offer",
            "priceCurrency": "BRL",
            "price": f"{p['preco'] / 100:.2f}",
            "availability": "https://schema.org/InStock",
            "url": f"{url_base}/{rel}",
        },
    }
    if p.get("imagem") and not p["imagem"].startswith("data:"):
        ld["image"] = p["imagem"]
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if not exemplo else ""
    corpo = f"""<main class="wrap">
<p class="migalha"><a href="../index.html">Início</a> &rsaquo; {e(p['marca_nome'])}</p>
<section class="produto"><div>{foto}</div><div>
<div class="loja">{e(p['marca_nome'])}</div><h1>{e(p['nome'])}</h1>
{antigo}<div class="preco">{dinheiro(p['preco'])}</div>{hist}
<a class="btn" style="margin-top:16px" href="{e(p.get('link') or '#')}" target="_blank" rel="sponsored nofollow noopener">Ver na loja</a>
<p class="nota">Preço visto em {dt.date.today().strftime('%d/%m/%Y')}. Pode mudar a qualquer momento: confirme na loja. {e(cfg['aviso_publicidade'])}</p>
{descricao}
</div></section></main>"""
    return _pagina(
        cfg, f"{p['nome']} por {dinheiro(p['preco'])} | {cfg['site_nome']}",
        f"{p['nome']} na {p['marca_nome']} por {dinheiro(p['preco'])}.",
        corpo, rel, exemplo, extra_head=extra, raiz="../",
    )


def _pagina_sobre(cfg, exemplo):
    corpo = f"""<main class="wrap"><section class="texto">
<h1>Como o {e(cfg['site_nome'])} funciona</h1>
<p>Reunimos ofertas de lojas parceiras e mostramos o preço de cada produto com um link para a página da loja.</p>
<p><strong>Como ganhamos dinheiro:</strong> somos afiliados. Quando você compra pelos nossos links, a loja paga uma comissão ao site. <strong>Você não paga nada a mais por isso.</strong></p>
<p><strong>Importante:</strong> a compra, o pagamento, a entrega e a troca são feitos diretamente com a loja. Não vendemos produtos. Preços e estoque mudam rápido e podem já ter mudado quando você chegar na loja.</p>
<p>{e(cfg['aviso_publicidade'])}</p>
{('<p>Contato: <a href="mailto:' + e(cfg['email_contato']) + '">' + e(cfg['email_contato']) + '</a></p>') if cfg.get('email_contato') else ''}
</section></main>"""
    return _pagina(cfg, f"Como funciona | {cfg['site_nome']}", "Como o site ganha dinheiro e o que esperar dos preços.", corpo, "sobre.html", exemplo)


def gerar_site(cfg, produtos, historico, pasta="docs", exemplo=False):
    os.makedirs(pasta, exist_ok=True)
    # Limpa só as páginas de produto antigas (para não acumular lixo).
    pasta_prod = os.path.join(pasta, "produto")
    if os.path.isdir(pasta_prod):
        for nome in os.listdir(pasta_prod):
            if nome.endswith(".html"):
                os.remove(os.path.join(pasta_prod, nome))

    _escrever(pasta, "index.html", _pagina_inicial(cfg, produtos, historico, exemplo))
    _escrever(pasta, "sobre.html", _pagina_sobre(cfg, exemplo))
    for p in produtos:
        _escrever(pasta, caminho_produto(p), _pagina_produto(cfg, p, historico, exemplo))

    url_base = cfg["site_url"].rstrip("/")
    hoje = dt.date.today().isoformat()
    urls = ["index.html", "sobre.html"] + [caminho_produto(p) for p in produtos]
    mapa = "\n".join(f"<url><loc>{e(url_base + '/' + u)}</loc><lastmod>{hoje}</lastmod></url>" for u in urls)
    _escrever(pasta, "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{mapa}\n</urlset>\n')
    if exemplo:
        _escrever(pasta, "robots.txt", "User-agent: *\nDisallow: /\n")
    else:
        _escrever(pasta, "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {url_base}/sitemap.xml\n")
    if cfg.get("dominio_proprio") and not exemplo:
        _escrever(pasta, "CNAME", cfg["dominio_proprio"].strip() + "\n")
    _escrever(pasta, "404.html", _pagina(cfg, "Página não encontrada", "Página não encontrada.", '<main class="wrap"><p class="vazio">Página não encontrada. <a href="' + e(cfg["site_url"].rstrip("/") + "/") + '">Voltar ao início</a>.</p></main>', "404.html", exemplo))
