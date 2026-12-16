"""Gera o site estático (pasta docs/) a partir da lista de ofertas.

Visual Max Promoção: fundo preto, detalhes em verde, lojas e categorias
como filtros no topo, oferta do dia em destaque e grade de ofertas.
"""

import datetime as dt
import hashlib
import html
import json
import os
import re
import unicodedata

from .selecao import desconto_pct, resumo_historico

FONTES = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Baloo+2:wght@800'
    '&family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">'
)

CSS = """
:root{--fundo:#0B0D0C;--card:#141816;--card2:#1B211E;--borda:#232A26;--borda2:#1E2522;--txt:#F2F5F3;--txt2:#C9D2CD;--suave:#9AA59F;--riscado:#8A958F;--verde:#22C55E;--verde2:#16A34A;--verde3:#4ADE80;--verdefundo:#0F1F16;--verdeborda:#1D4D31}
*{box-sizing:border-box}
body{margin:0;background:var(--fundo);color:var(--txt);font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;line-height:1.4}
a{color:var(--verde);text-decoration:none}a:hover{color:var(--verde3)}
button{font-family:inherit}
.wrap{max-width:1280px;margin:0 auto;padding:0 20px}
.aviso{background:#060706;color:var(--suave);font-size:12px;padding:7px 0;text-align:center}
.exemplo{background:#3b2f05;color:#fde68a;font-size:14px;padding:10px 0;text-align:center;font-weight:600}
.titulo{font-family:'Space Grotesk',Inter,sans-serif}

header.topo{border-bottom:1px solid var(--borda2);background:var(--fundo);position:sticky;top:0;z-index:10}
.topo .wrap{display:flex;flex-wrap:wrap;align-items:center;gap:20px;padding-top:14px;padding-bottom:14px}
.logo{display:flex;flex-direction:column;align-items:center;gap:2px;color:var(--txt)}
.logo:hover{color:var(--txt)}
.logo .mp{font-family:'Baloo 2','Space Grotesk',sans-serif;font-weight:800;font-size:38px;line-height:.9;letter-spacing:-1px}
.logo .nome{display:flex;align-items:center;gap:6px;font-family:'Baloo 2','Space Grotesk',sans-serif;font-weight:800;font-size:24px;line-height:1;letter-spacing:-.5px}
.branco{color:#fff}.verde{color:var(--verde)}
.busca{flex:1 1 300px;display:flex;align-items:center;gap:10px;background:var(--card);border:1px solid var(--borda);border-radius:12px;padding:0 16px;height:46px}
.busca input{flex:1;min-width:0;background:transparent;border:0;outline:none;color:var(--txt);font:15px Inter,sans-serif}
.busca:focus-within{border-color:var(--verde)}
nav.menu{display:flex;gap:18px;font-size:15px;font-weight:500}
nav.menu a{color:var(--suave)}nav.menu a.ativo,nav.menu a:hover{color:var(--txt)}

main.wrap{padding-top:24px;padding-bottom:56px;display:flex;flex-direction:column;gap:26px}
.secao-topo{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.secao-topo h2{margin:0;font-size:18px;font-weight:600}
.secao-topo span{font-size:13px;color:var(--suave)}
.chips{display:flex;flex-wrap:wrap;gap:10px}
.loja-chip{display:flex;align-items:center;gap:10px;height:46px;padding:0 16px 0 7px;border-radius:999px;cursor:pointer;font:600 14px Inter,sans-serif;background:var(--card);border:1px solid var(--borda);color:var(--txt2)}
.loja-chip .bola{min-width:32px;height:32px;padding:0 4px;border-radius:999px;display:flex;align-items:center;justify-content:center;font:700 11px Inter,sans-serif;color:#0B0D0C}
.loja-chip .qtd{font-weight:500;color:var(--suave);font-size:12px}
.loja-chip:hover,.cat-chip:hover{border-color:var(--verde)}
.loja-chip.on{background:var(--verdefundo);border-color:var(--verde);color:var(--txt)}
.cat-chip{height:42px;padding:0 16px;border-radius:10px;cursor:pointer;font:500 14px Inter,sans-serif;background:transparent;border:1px solid var(--borda);color:var(--txt2)}
.cat-chip.on{background:var(--verde);border-color:var(--verde);color:#0B0D0C}
.lojas-mais{display:none}
.lojas-abertas .lojas-mais{display:contents}
.ver-lojas{height:46px;padding:0 16px;border-radius:999px;cursor:pointer;background:transparent;border:1px dashed var(--borda);color:var(--suave);font:500 14px Inter,sans-serif}

.grupo{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;background:var(--verdefundo);border:1px solid var(--verdeborda);border-radius:16px;padding:18px 24px}
.grupo .txt{display:flex;align-items:center;gap:14px}
.grupo .icone{width:44px;height:44px;border-radius:50%;background:var(--verde);display:flex;align-items:center;justify-content:center;flex:none}
.grupo b{display:block;font-size:18px}.grupo small{display:block;font-size:14px;color:#A7B3AC;margin-top:2px}
.grupo .botoes{display:flex;gap:10px;flex-wrap:wrap}
.btn{display:inline-block;text-align:center;background:var(--verde);color:#0B0D0C;font-weight:700;font-size:15px;padding:12px 20px;border-radius:10px}
.btn:hover{background:var(--verde2);color:#0B0D0C}
.btn-borda{display:inline-block;border:1px solid var(--verde);color:var(--verde);font-weight:600;font-size:15px;padding:11px 20px;border-radius:10px}

.destaque{display:flex;flex-wrap:wrap;gap:24px;background:var(--card);border:1px solid var(--borda);border-radius:18px;padding:24px}
.destaque .foto{flex:1 1 300px;min-height:260px;max-height:360px;border-radius:14px;background:#fff;display:flex;align-items:center;justify-content:center;overflow:hidden}
.destaque .foto img{width:100%;height:100%;max-height:360px;object-fit:contain;padding:16px}
.destaque .info{flex:999 1 420px;display:flex;flex-direction:column;gap:14px;justify-content:center}
.selo-dia{background:var(--verde);color:#0B0D0C;font-weight:700;font-size:12px;letter-spacing:.6px;padding:5px 10px;border-radius:6px}
.destaque h1{margin:0;font-size:32px;line-height:1.15;font-weight:700;letter-spacing:-.5px}
.destaque h1 a{color:var(--txt)}
.precos{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.riscado{color:var(--riscado);text-decoration:line-through}
.preco-grande{font-family:'Space Grotesk',sans-serif;font-size:44px;font-weight:700;color:var(--verde)}
.pct{background:#123821;color:var(--verde3);font-weight:700;font-size:14px;padding:4px 10px;border-radius:6px}
.tag{border:1px solid var(--borda);border-radius:8px;padding:7px 12px;font-size:13px;color:var(--txt2)}
.tag.menor{border-color:var(--verdeborda);color:var(--verde3)}

.barra{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.barra h2{margin:0;font-size:24px;font-weight:700}
.barra .dir{display:flex;align-items:center;gap:12px;font-size:14px;color:var(--suave)}
select{background:var(--card);color:var(--txt);border:1px solid var(--borda);border-radius:10px;padding:9px 12px;font:14px Inter,sans-serif}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--borda2);border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px}
.card:hover{border-color:#2E3833}
.card .cab{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:var(--suave)}
.card .cab b{color:var(--txt2);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .foto{position:relative;display:block;aspect-ratio:4/3;border-radius:10px;background:#fff;overflow:hidden}
.card .foto::after{content:'Sem foto';position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#7A847F;font-size:13px;background:var(--card2)}
.card .foto img{position:relative;z-index:1;width:100%;height:100%;object-fit:contain;padding:10px;background:#fff}
.card .off{position:absolute;z-index:2;top:8px;left:8px;background:var(--verde);color:#0B0D0C;font-weight:700;font-size:12px;padding:3px 8px;border-radius:6px}
.card h3{margin:0;font-size:15px;font-weight:500;line-height:1.35;min-height:40px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card h3 a{color:var(--txt)}
.card .antigo{font-size:13px;color:var(--riscado);text-decoration:line-through;min-height:18px}
.card .preco{font-family:'Space Grotesk',sans-serif;font-size:24px;font-weight:700;color:var(--verde)}
.card .menor{font-size:12px;color:var(--verde3)}
.card .btn{margin-top:auto;padding:11px;font-size:14px;font-weight:600}
.mais{display:block;margin:24px auto 0;padding:13px 28px;border:1px solid var(--verde);border-radius:12px;background:transparent;color:var(--verde);font-size:15px;font-weight:600;cursor:pointer}
.mais:hover{background:var(--verdefundo)}
.vazio{background:var(--card);border:1px solid var(--borda);border-radius:14px;padding:40px;text-align:center;color:var(--suave)}
.nota{font-size:13px;color:var(--suave)}

.migalha{font-size:14px;color:var(--suave)}.migalha a{color:var(--suave)}
.produto{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px;background:var(--card);border:1px solid var(--borda);border-radius:18px;padding:24px}
.produto .foto{background:#fff;border-radius:14px;display:flex;align-items:center;justify-content:center;min-height:300px}
.produto .foto img{width:100%;max-height:460px;object-fit:contain;padding:16px}
.produto h1{font-size:26px;margin:6px 0 4px;line-height:1.2}
.produto .info{display:flex;flex-direction:column;gap:14px}
.produto .desc{color:var(--txt2);font-size:15px;line-height:1.6}
.texto{background:var(--card);border:1px solid var(--borda);border-radius:18px;padding:28px;max-width:780px;color:var(--txt2);line-height:1.6}
.texto h1{color:var(--txt);margin-top:0}

footer{border-top:1px solid var(--borda2);font-size:13px;color:var(--riscado)}
footer .wrap{padding-top:28px;padding-bottom:28px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px}
footer p{margin:0;max-width:640px}footer b{color:var(--txt)}
@media(max-width:720px){
.destaque{padding:16px}.destaque .foto{min-height:200px;max-height:240px}.destaque .foto img{max-height:240px}
.chips{flex-wrap:nowrap;overflow-x:auto;padding-bottom:6px;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.loja-chip,.cat-chip,.ver-lojas{flex:none}
.produto{grid-template-columns:1fr}.destaque h1{font-size:24px}.preco-grande{font-size:34px}
nav.menu{display:none}.logo .mp{font-size:30px}.logo .nome{font-size:19px}
.grade{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card{padding:10px}.card .preco{font-size:20px}
}
"""

JS = """
(function(){
var cards=[].slice.call(document.querySelectorAll('#grade .card'));
if(!cards.length)return;
var q=document.getElementById('q'),ord=document.getElementById('ord'),vazio=document.getElementById('vazio');
var grade=document.getElementById('grade'),mais=document.getElementById('mais'),cont=document.getElementById('cont');
var lojaChips=[].slice.call(document.querySelectorAll('.loja-chip')),catChips=[].slice.call(document.querySelectorAll('.cat-chip'));
var PASSO=60,limite=PASSO,loja='',cat='';
function norm(s){return (s||'').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')}
function marcar(lista,attr,valor){lista.forEach(function(b){var on=b.getAttribute(attr)===valor;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on?'true':'false')})}
function aplicar(zerar){
 if(zerar)limite=PASSO;
 var t=norm(q?q.value:''),n=0,vis=0;
 cards.forEach(function(c){
  var ok=(!t||c.dataset.nome.indexOf(t)>-1||norm(c.dataset.marca).indexOf(t)>-1)&&(!loja||c.dataset.marca===loja)&&(!cat||c.dataset.cat===cat);
  if(ok){n++;if(vis<limite){c.style.display='';vis++;}else{c.style.display='none';}}
  else{c.style.display='none';}
 });
 vazio.style.display=n?'none':'block';
 if(cont)cont.textContent=n+(n===1?' oferta':' ofertas');
 if(mais){mais.style.display=n>vis?'block':'none';mais.textContent='Ver mais ofertas ('+(n-vis)+')';}
}
lojaChips.forEach(function(b){b.addEventListener('click',function(){loja=b.getAttribute('data-loja');marcar(lojaChips,'data-loja',loja);aplicar(true)})});
catChips.forEach(function(b){b.addEventListener('click',function(){cat=b.getAttribute('data-cat');marcar(catChips,'data-cat',cat);aplicar(true)})});
var ver=document.getElementById('ver-lojas');
if(ver)ver.addEventListener('click',function(){var box=document.getElementById('lojas');var ab=box.classList.toggle('lojas-abertas');ver.textContent=ab?'Ver menos':ver.getAttribute('data-txt')});
function ordenar(){
 var k=ord.value,arr=cards.slice();
 arr.sort(function(a,b){
  if(k==='menor')return a.dataset.preco-b.dataset.preco;
  if(k==='maior')return b.dataset.preco-a.dataset.preco;
  if(k==='desc')return b.dataset.desc-a.dataset.desc;
  return a.dataset.ordem-b.dataset.ordem;
 });
 arr.forEach(function(c){grade.appendChild(c)});
 aplicar(true);
}
if(q)q.addEventListener('input',function(){aplicar(true)});
if(ord)ord.addEventListener('change',ordenar);
if(mais)mais.addEventListener('click',function(){limite+=PASSO;aplicar(false)});
aplicar(true);
})();
"""

# Categorias do site: a primeira regra que bater vale. As palavras são
# procuradas no nome do produto e na categoria que a loja informa (sem acento).
# Lojas que só vendem um tipo de produto: a categoria vem direto da loja.
LOJA_CATEGORIA = {
    "livrarias curitiba": "Livros",
    "toymania": "Brinquedos",
    "candide": "Brinquedos",
    "promofarma": "Beleza e Saúde",
    "vapza alimentos": "Alimentos",
    "amakha paris": "Beleza e Saúde",
}

# Regras que precisam vir antes das outras (ex.: "Arandela Xbox" é luminária, não videogame).
ANTES = [
    ("Casa", ["arandela", "luminaria", "lampada", "plafon", "pendente"]),
    ("Beleza e Saúde", ["comprimido", "comprimidos", "generico", "cmp", "protein", "proteina", "nutridrink", "sombra", "sombras", "paleta", "iluminador", "labial", "gloss", "rimel", "esmalte", "base liquida", "blush", "facial", "faciais", "serum", "make", "cabelo", "skincare", "acido hialuronico"]),
]

CATEGORIAS = [
    ("Pets", ["racao", "pet", "pets", "cachorro", "cachorros", "gato", "gatos", "coleira", "arranhador", "caminha", "petisco", "aquario"]),
    ("Games", ["gamer", "ps5", "ps4", "playstation", "xbox", "nintendo", "switch", "console", "controle", "headset", "fifa", "ea sports", "jogo ps", "jogo xbox", "mousepad"]),
    ("Informática", ["notebook", "ssd", "hd externo", "monitor", "computador", "pc", "impressora", "roteador", "webcam", "teclado", "mouse", "memoria ram", "placa de video", "processador", "hardware", "pendrive", "gabinete", "fonte atx", "technology"]),
    ("Celulares", ["celular", "smartphone", "iphone", "galaxy", "smartwatch", "carregador", "capinha", "power bank", "powerbank"]),
    ("TV e Som", ["smart tv", "televisao", "tv", "caixa de som", "soundbar", "fone", "fones", "headphone", "home theater"]),
    ("Eletrodomésticos", ["ar condicionado", "air fryer", "fritadeira", "liquidificador", "cafeteira", "aspirador", "ventilador", "climatizador", "micro-ondas", "microondas", "geladeira", "refrigerador", "fogao", "cooktop", "lava", "batedeira", "processador de alimentos", "mixer", "panela eletrica", "eletrodomestico", "eletrodomesticos", "nutribullet", "sanduicheira", "torradeira", "ferro de passar"]),
    ("Ferramentas", ["furadeira", "parafusadeira", "ferramenta", "ferramentas", "serra", "esmerilhadeira", "lixadeira", "andaime", "trena", "alicate", "chave de", "jogo de chaves", "compressor", "lavadora de alta pressao", "construcao"]),
    ("Esportes", ["chuteira", "bola", "futebol", "society", "camisa de time", "bicicleta", "boxe", "raquete", "whey", "halter", "academia", "corrida", "esportivo", "esportiva", "esporte", "esportes", "basquete", "volei", "natacao", "caneleira", "luva de goleiro", "patins", "skate"]),
    ("Beleza e Saúde", ["perfume", "perfumaria", "shampoo", "condicionador", "hidratante", "maquiagem", "secador", "chapinha", "prancha", "creme", "batom", "protetor solar", "desodorante", "remedio", "remedios", "cosmeticos", "comprimidos", "capsulas", "vitamina", "suplemento", "xarope", "pomada", "colonia"]),
    ("Brinquedos", ["brinquedo", "brinquedos", "boneca", "boneco", "lego", "pelucia", "carrinho", "quebra-cabeca", "jogo de tabuleiro", "fun divirta-se"]),
    ("Moda", ["camiseta", "camisa", "tenis", "calca", "bermuda", "vestido", "jaqueta", "moletom", "conjunto", "sapato", "sandalia", "bota", "short", "blusa", "saia", "roupa", "roupas", "fashion", "moda", "meia", "cueca", "pijama", "bolsa", "mochila", "bone", "chinelo", "regata", "jeans", "infantil", "cropped", "shorts", "t shirt", "polo", "legging"]),
    ("Casa", ["panela", "panelas", "cama", "mesa", "banho", "toalha", "travesseiro", "colchao", "luminaria", "arandela", "lampada", "organizador", "organizadora", "pote", "potes", "lixeira", "decoracao", "sofa", "cadeira", "armario", "guarda roupa", "cozinha", "talher", "copo", "garrafa", "casa", "moveis", "lencol", "edredom", "tapete", "cortina"]),
    ("Alimentos", ["arroz", "feijao", "graos", "cafe", "cha", "chocolate", "biscoito", "food", "alimento", "alimentos", "tempero", "azeite"]),
    ("Livros", ["livro", "livros", "edicao", "historias", "entertainment", "revista", "quadrinho"]),
]

CORES_LOJA = ["#F59E0B", "#F97316", "#FACC15", "#EF4444", "#3B82F6", "#0EA5E9", "#A78BFA", "#E11D48", "#14B8A6", "#F472B6", "#84CC16", "#FB7185", "#38BDF8", "#FCD34D"]

LOJAS_VISIVEIS = 10  # as demais ficam atrás do botão "Ver todas as lojas"


def e(texto):
    return html.escape(str(texto if texto is not None else ""), quote=True)


def dinheiro(centavos):
    valor = f"{centavos / 100:,.2f}"
    return "R$ " + valor.replace(",", "X").replace(".", ",").replace("X", ".")


def _sem_acento(texto):
    return unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()


def slug(texto, max_len=60):
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:max_len].strip("-") or "produto"


def caminho_produto(p):
    return f"produto/{slug(p['nome'])}-{slug(p['id'], 20)}.html"


def categoria_de(p):
    fixa = LOJA_CATEGORIA.get((p.get("marca_nome") or "").strip().lower())
    if fixa:
        return fixa
    texto = " " + re.sub(r"[^a-z0-9]+", " ", _sem_acento(p.get("nome", "") + " " + (p.get("categoria") or ""))) + " "
    if re.search(r" \d+ ?mg ", texto) or re.search(r"\d mg ", texto):
        return "Beleza e Saúde"
    for nome, palavras in ANTES + CATEGORIAS:
        for w in palavras:
            if " " + re.sub(r"[^a-z0-9]+", " ", w).strip() + " " in texto:
                return nome
    return "Outros"


def e_remedio(p):
    """Remédios não vão para a Oferta do dia e ficam no fim da ordem padrão."""
    t = " " + re.sub(r"[^a-z0-9]+", " ", _sem_acento(p.get("nome", ""))) + " "
    return bool(re.search(r"\d ?mg ", t) or re.search(r" (comprimido|comprimidos|capsulas|generico|xarope|cmp|drageas) ", t)
                or (p.get("marca_nome") or "").strip().lower() == "promofarma")


def nome_loja(p):
    nome = (p.get("marca_nome") or "").strip()
    return "Outras lojas" if not nome or nome.lower() == "loja parceira" else nome


def _iniciais(nome):
    partes = [x for x in re.split(r"[\s\-]+", nome) if x]
    if len(partes) >= 2:
        return (partes[0][0] + partes[1][0]).upper()
    return nome[:2].capitalize() if len(nome) > 3 else nome[:1].upper()


def _cor(nome):
    return CORES_LOJA[int(hashlib.md5(nome.encode()).hexdigest(), 16) % len(CORES_LOJA)]


def _escrever(pasta, rel, conteudo):
    destino = os.path.join(pasta, rel)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "w", encoding="utf-8") as f:
        f.write(conteudo)


SETA = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#22C55E" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6l7 7 4-4 7 7"/><path d="M21 10v6h-6"/></svg>')

LUPA = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#9AA59F" stroke-width="2" '
        'stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>')

FAVICON = ("data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='14' fill='%230B0D0C'/%3E"
           "%3Ctext x='32' y='44' text-anchor='middle' font-family='Arial Black,Arial,sans-serif' font-weight='900' font-size='30'%3E"
           "%3Ctspan fill='%23ffffff'%3EM%3C/tspan%3E%3Ctspan fill='%2322C55E'%3EP%3C/tspan%3E%3C/text%3E%3C/svg%3E")


def _pagina(cfg, titulo, descricao, corpo, rel, exemplo, extra_head="", raiz="", ativo="ofertas"):
    nome = cfg["site_nome"]
    url_base = cfg["site_url"].rstrip("/")
    faixa_exemplo = (
        '<div class="exemplo">MODO DE EXEMPLO: produtos, preços e lojas abaixo são fictícios, '
        "só para você ver como o site fica.</div>"
        if exemplo
        else ""
    )
    robots = '<meta name="robots" content="noindex,nofollow">' if exemplo else ""
    canonical = f'<link rel="canonical" href="{e(url_base + "/" + (rel if rel != "index.html" else ""))}">' if not exemplo else ""
    busca = (
        f'<label class="busca">{LUPA}<input id="q" type="search" placeholder="Buscar produto, marca ou loja" aria-label="Buscar ofertas"></label>'
        if rel == "index.html"
        else f'<a class="busca" href="{raiz}index.html" style="color:#9AA59F">{LUPA}<span>Buscar ofertas</span></a>'
    )
    redes = ""
    if cfg.get("tiktok_link"):
        redes += f'<a href="{e(cfg["tiktok_link"])}" rel="noopener" target="_blank">TikTok</a>'
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<meta name="theme-color" content="#0B0D0C">
<link rel="icon" href="{FAVICON}">
{robots}{canonical}{extra_head}
{FONTES}
<style>{CSS}</style></head><body>
<div class="aviso">{e(cfg["aviso_publicidade"])}</div>{faixa_exemplo}
<header class="topo"><div class="wrap">
<a class="logo" href="{raiz}index.html" aria-label="{e(nome)}, página inicial">
<span class="mp"><span class="branco">M</span><span class="verde">P</span></span>
<span class="nome"><span><span class="branco">Max</span><span class="verde">Promoção</span></span>{SETA}</span>
</a>
{busca}
<nav class="menu"><a href="{raiz}index.html" class="{'ativo' if ativo == 'ofertas' else ''}">Ofertas</a><a href="{raiz}sobre.html" class="{'ativo' if ativo == 'sobre' else ''}">Como funciona</a>{redes}</nav>
</div></header>
{corpo}
<footer><div class="wrap">
<span><b>{e(nome)}</b> · {e(cfg.get("dominio_proprio") or url_base.replace("https://", ""))}</span>
<p>Não vendemos produtos: a compra, o pagamento e a entrega são feitos pela loja. {e(cfg["aviso_publicidade"])} Preços e estoque podem mudar a qualquer momento: confira sempre na loja. &copy; {dt.date.today().year} {e(nome)}.</p>
</div></footer>
</body></html>"""


def _foto(p, cls_carregar="lazy"):
    if not p.get("imagem"):
        return ""
    return (f'<img src="{e(p["imagem"])}" alt="{e(p["nome"])}" loading="{cls_carregar}" '
            f'referrerpolicy="no-referrer" onerror="this.style.display=\'none\'">')


def _card(p, ordem, historico, raiz=""):
    d = desconto_pct(p)
    _, _, e_menor = resumo_historico(historico, p)
    loja = nome_loja(p)
    pagina = raiz + caminho_produto(p)
    off = f'<span class="off">-{d}%</span>' if d else ""
    antigo = dinheiro(p["preco_lista"]) if d else ""
    menor = '<span class="menor">Menor preço que vimos</span>' if e_menor else ""
    return f"""<article class="card" data-nome="{e(slug(p['nome']).replace('-', ' '))}" data-marca="{e(loja)}" data-cat="{e(categoria_de(p))}" data-preco="{p['preco']}" data-desc="{d}" data-ordem="{ordem}">
<div class="cab"><b>{e(loja)}</b><span>{e(categoria_de(p))}</span></div>
<a class="foto" href="{pagina}">{_foto(p)}{off}</a>
<h3><a href="{pagina}">{e(p['nome'])}</a></h3>
<div><div class="antigo">{antigo}</div><div class="preco">{dinheiro(p['preco'])}</div>{menor}</div>
<a class="btn" href="{e(p.get('link') or '#')}" target="_blank" rel="sponsored nofollow noopener">Ver oferta</a>
</article>"""


def _grupo(cfg):
    zap = cfg.get("whatsapp_link") or ""
    tg = cfg.get("telegram_link_canal") or ""
    if not zap and not tg:
        return ""
    botoes = ""
    if zap:
        botoes += f'<a class="btn" href="{e(zap)}" target="_blank" rel="noopener">Entrar no WhatsApp</a>'
    if tg:
        botoes += f'<a class="btn-borda" href="{e(tg)}" target="_blank" rel="noopener">Telegram</a>'
    return f"""<section class="grupo" aria-label="Grupo de ofertas">
<div class="txt"><span class="icone"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#0B0D0C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.4 8.4 0 0 1-12.4 7.4L3 21l2.1-5.4A8.4 8.4 0 1 1 21 11.5z"/></svg></span>
<div><b class="titulo">Receba as melhores ofertas no seu celular</b><small>Entre no grupo gratuito e seja avisado assim que a promoção aparecer.</small></div></div>
<div class="botoes">{botoes}</div></section>"""


def _oferta_do_dia(produtos, historico):
    candidatos = [p for p in produtos if p.get("imagem") and desconto_pct(p) >= 10 and p.get("link") and not e_remedio(p)]
    if not candidatos:
        return ""
    hoje = dt.date.today().toordinal()
    # Entre os 10 maiores descontos, troca a cada dia (para não repetir sempre o mesmo).
    top = sorted(candidatos, key=lambda p: -desconto_pct(p))[:10]
    p = top[hoje % len(top)]
    d = desconto_pct(p)
    _, _, e_menor = resumo_historico(historico, p)
    tags = f'<span class="tag menor">Menor preço que vimos</span>' if e_menor else ""
    return f"""<section class="destaque" aria-label="Oferta do dia">
<a class="foto" href="{caminho_produto(p)}">{_foto(p, "eager")}</a>
<div class="info">
<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="selo-dia">OFERTA DO DIA</span><span class="nota">{e(nome_loja(p))} · {e(categoria_de(p))}</span></div>
<h1 class="titulo"><a href="{caminho_produto(p)}">{e(p['nome'])}</a></h1>
<div class="precos"><span class="riscado" style="font-size:16px">{dinheiro(p['preco_lista'])}</span><span class="preco-grande">{dinheiro(p['preco'])}</span><span class="pct">-{d}%</span></div>
{('<div style="display:flex;gap:10px;flex-wrap:wrap">' + tags + '</div>') if tags else ''}
<div><a class="btn" style="font-size:16px;padding:14px 28px" href="{e(p['link'])}" target="_blank" rel="sponsored nofollow noopener">Ver oferta na loja</a></div>
</div></section>"""


def _pagina_inicial(cfg, produtos, historico, exemplo):
    contagem_loja = {}
    contagem_cat = {}
    for p in produtos:
        contagem_loja[nome_loja(p)] = contagem_loja.get(nome_loja(p), 0) + 1
        c = categoria_de(p)
        contagem_cat[c] = contagem_cat.get(c, 0) + 1
    lojas = sorted(contagem_loja, key=lambda n: (n == "Outras lojas", -contagem_loja[n], n))
    def chip_loja(n):
        return (f'<button type="button" class="loja-chip" data-loja="{e(n)}" aria-pressed="false">'
                f'<span class="bola" style="background:{_cor(n)}">{e(_iniciais(n))}</span>{e(n)}'
                f'<span class="qtd">{contagem_loja[n]}</span></button>')
    chips_lojas = ('<button type="button" class="loja-chip on" data-loja="" aria-pressed="true">'
                   '<span class="bola" style="background:#22C55E">✓</span>Todas</button>')
    chips_lojas += "".join(chip_loja(n) for n in lojas[:LOJAS_VISIVEIS])
    if len(lojas) > LOJAS_VISIVEIS:
        txt = f"Ver todas as lojas (+{len(lojas) - LOJAS_VISIVEIS})"
        chips_lojas += f'<span class="lojas-mais">{"".join(chip_loja(n) for n in lojas[LOJAS_VISIVEIS:])}</span>'
        chips_lojas += f'<button type="button" class="ver-lojas" id="ver-lojas" data-txt="{e(txt)}">{e(txt)}</button>'

    ordem_cats = [c for c, _ in CATEGORIAS if c in contagem_cat] + (["Outros"] if "Outros" in contagem_cat else [])
    chips_cats = '<button type="button" class="cat-chip on" data-cat="" aria-pressed="true">Todas</button>'
    chips_cats += "".join(f'<button type="button" class="cat-chip" data-cat="{e(c)}" aria-pressed="false">{e(c)}</button>' for c in ordem_cats)

    cartoes = "\n".join(_card(p, i, historico) for i, p in enumerate(produtos))
    agora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).strftime("%d/%m/%Y às %H:%M")
    corpo = f"""<main class="wrap">
<section aria-label="Lojas">
<div class="secao-topo"><h2 class="titulo">Lojas</h2><span>Clique para filtrar</span></div>
<div class="chips" id="lojas">{chips_lojas}</div>
</section>
<section aria-label="Categorias"><div class="chips">{chips_cats}</div></section>
{_grupo(cfg)}
{_oferta_do_dia(produtos, historico)}
<section aria-label="Ofertas">
<div class="barra"><h2 class="titulo">Promoções de hoje</h2>
<div class="dir"><span id="cont">{len(produtos)} ofertas</span>
<select id="ord" aria-label="Ordenar"><option value="padrao">Destaques</option><option value="desc">Maiores descontos</option><option value="menor">Menor preço</option><option value="maior">Maior preço</option></select></div></div>
<div class="grade" id="grade">{cartoes}</div>
<p class="vazio" id="vazio" style="display:none">Nenhuma oferta com esses filtros agora.</p>
<button class="mais" id="mais" type="button" style="display:none">Ver mais ofertas</button>
<p class="nota" style="margin-top:20px">Atualizado em {agora} (horário de Brasília). Os links são de afiliado.</p>
</section>
</main><script>{JS}</script>"""
    return _pagina(
        cfg, f"{cfg['site_nome']}: ofertas e promoções do dia", cfg["site_descricao"],
        corpo, "index.html", exemplo,
    )


def _pagina_produto(cfg, p, historico, exemplo, relacionados):
    d = desconto_pct(p)
    menor, n, e_menor = resumo_historico(historico, p)
    loja = nome_loja(p)
    cat = categoria_de(p)
    antigo = f'<span class="riscado" style="font-size:16px">{dinheiro(p["preco_lista"])}</span>' if d else ""
    pct = f'<span class="pct">-{d}%</span>' if d else ""
    tags = ""
    if e_menor and n >= 3:
        tags += '<span class="tag menor">Menor preço que vimos</span>'
    if n >= 3 and menor:
        tags += f'<span class="tag">Menor preço registrado aqui: {dinheiro(menor)}</span>'
    descricao = f'<p class="desc">{e(p["descricao"])}</p>' if p.get("descricao") else ""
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
    mais = ""
    if relacionados:
        mais = ('<section><div class="barra"><h2 class="titulo" style="font-size:20px">Mais ofertas de ' + e(cat) + '</h2></div>'
                '<div class="grade">' + "".join(_card(r, i, historico, raiz="../") for i, r in enumerate(relacionados)) + "</div></section>")
    corpo = f"""<main class="wrap">
<p class="migalha" style="margin:0"><a href="../index.html">Início</a> &rsaquo; {e(cat)} &rsaquo; {e(loja)}</p>
<section class="produto"><div class="foto">{_foto(p, "eager")}</div><div class="info">
<span class="nota">{e(loja)} · {e(cat)}</span>
<h1 class="titulo">{e(p['nome'])}</h1>
<div class="precos">{antigo}<span class="preco-grande">{dinheiro(p['preco'])}</span>{pct}</div>
{('<div style="display:flex;gap:10px;flex-wrap:wrap">' + tags + '</div>') if tags else ''}
<div><a class="btn" style="font-size:16px;padding:14px 28px" href="{e(p.get('link') or '#')}" target="_blank" rel="sponsored nofollow noopener">Ver oferta na loja</a></div>
<p class="nota">Preço visto em {dt.date.today().strftime('%d/%m/%Y')}. Pode mudar a qualquer momento: confirme na loja. {e(cfg['aviso_publicidade'])}</p>
{descricao}
</div></section>
{mais}
</main>"""
    return _pagina(
        cfg, f"{p['nome']} por {dinheiro(p['preco'])} | {cfg['site_nome']}",
        f"{p['nome']} na {loja} por {dinheiro(p['preco'])}.",
        corpo, rel, exemplo, extra_head=extra, raiz="../",
    )


def _pagina_sobre(cfg, exemplo):
    corpo = f"""<main class="wrap"><section class="texto">
<h1 class="titulo">Como o {e(cfg['site_nome'])} funciona</h1>
<p>Reunimos ofertas de lojas parceiras e mostramos o preço de cada produto com um link direto para a página da loja.</p>
<p><strong>Como ganhamos dinheiro:</strong> somos afiliados. Quando você compra pelos nossos links, a loja paga uma comissão ao site. <strong>Você não paga nada a mais por isso.</strong></p>
<p><strong>Importante:</strong> a compra, o pagamento, a entrega e a troca são feitos diretamente com a loja. Não vendemos produtos. Preços e estoque mudam rápido e podem já ter mudado quando você chegar na loja.</p>
<p>{e(cfg['aviso_publicidade'])}</p>
{('<p>Contato: <a href="mailto:' + e(cfg['email_contato']) + '">' + e(cfg['email_contato']) + '</a></p>') if cfg.get('email_contato') else ''}
</section></main>"""
    return _pagina(cfg, f"Como funciona | {cfg['site_nome']}", "Como o site ganha dinheiro e o que esperar dos preços.",
                   corpo, "sobre.html", exemplo, ativo="sobre")


def gerar_site(cfg, produtos, historico, pasta="docs", exemplo=False):
    os.makedirs(pasta, exist_ok=True)
    # Ordem padrão: mantém a do robô, mas remédios vão para o fim da vitrine.
    produtos = sorted(produtos, key=e_remedio)
    # Limpa só as páginas de produto antigas (para não acumular lixo).
    pasta_prod = os.path.join(pasta, "produto")
    if os.path.isdir(pasta_prod):
        for nome in os.listdir(pasta_prod):
            if nome.endswith(".html"):
                os.remove(os.path.join(pasta_prod, nome))

    por_cat = {}
    for p in produtos:
        por_cat.setdefault(categoria_de(p), []).append(p)

    _escrever(pasta, "index.html", _pagina_inicial(cfg, produtos, historico, exemplo))
    _escrever(pasta, "sobre.html", _pagina_sobre(cfg, exemplo))
    for p in produtos:
        irmaos = [x for x in por_cat.get(categoria_de(p), []) if x["id"] != p["id"] and x.get("imagem")]
        irmaos.sort(key=lambda x: -desconto_pct(x))
        _escrever(pasta, caminho_produto(p), _pagina_produto(cfg, p, historico, exemplo, irmaos[:4]))

    url_base = cfg["site_url"].rstrip("/")
    hoje = dt.date.today().isoformat()
    urls = ["", "sobre.html"] + [caminho_produto(p) for p in produtos]
    mapa = "\n".join(f"<url><loc>{e(url_base + '/' + u)}</loc><lastmod>{hoje}</lastmod></url>" for u in urls)
    _escrever(pasta, "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{mapa}\n</urlset>\n')
    if exemplo:
        _escrever(pasta, "robots.txt", "User-agent: *\nDisallow: /\n")
    else:
        _escrever(pasta, "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {url_base}/sitemap.xml\n")
    if cfg.get("dominio_proprio") and not exemplo:
        _escrever(pasta, "CNAME", cfg["dominio_proprio"].strip() + "\n")
    _escrever(pasta, "404.html", _pagina(
        cfg, "Página não encontrada", "Página não encontrada.",
        '<main class="wrap"><p class="vazio">Essa oferta não está mais aqui. <a href="' + e(url_base + "/") + '">Ver as ofertas de hoje</a>.</p></main>',
        "404.html", exemplo, raiz=url_base + "/"))
