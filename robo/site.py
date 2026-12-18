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
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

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
.ml{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;background:var(--card);border:1px solid var(--borda);border-left:4px solid #FFE600;border-radius:16px;padding:18px 24px}
.ml .txt{display:flex;align-items:center;gap:14px}
.ml .icone{width:44px;height:44px;border-radius:50%;background:#FFE600;display:flex;align-items:center;justify-content:center;flex:none}
.ml b{display:block;font-size:18px}.ml small{display:block;font-size:14px;color:#A7B3AC;margin-top:2px}
.btn-ml{display:inline-block;background:#FFE600;color:#2D3277;font-weight:700;font-size:15px;padding:12px 20px;border-radius:10px}
.btn-ml:hover{background:#F5DB00;color:#2D3277}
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
.carrossel{position:relative;display:grid}
.carrossel .destaque{grid-area:1/1;opacity:0;visibility:hidden;transition:opacity .5s ease,visibility .5s}
.carrossel .destaque.ativo{opacity:1;visibility:visible}
.carrossel .seta{position:absolute;top:50%;transform:translateY(-50%);z-index:3;width:40px;height:40px;border-radius:50%;border:1px solid var(--borda);background:rgba(11,13,12,.85);color:var(--txt);font-size:22px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center}
.carrossel .seta:hover{border-color:var(--verde);color:var(--verde)}
.carrossel .ant{left:-14px}.carrossel .prox{right:-14px}
.pontos{display:flex;justify-content:center;gap:8px;margin-top:12px}
.pontos button{width:9px;height:9px;padding:0;border-radius:999px;border:0;background:var(--borda);cursor:pointer;transition:width .3s,background .3s}
.pontos button.on{width:26px;background:var(--verde)}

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
.card .foto::after{content:'';position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#7A847F;font-size:13px;background:var(--card2)}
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
.carrossel .seta{display:none}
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
var car=document.getElementById('carrossel');
if(!car)return;
var slides=[].slice.call(car.querySelectorAll('.destaque')),pontos=document.getElementById('pontos'),i=0,timer=null;
function vivos(){return slides.filter(function(s){return !s.classList.contains('quebrado')})}
function montarPontos(){
 if(!pontos)return;pontos.innerHTML='';
 vivos().forEach(function(s,k){var b=document.createElement('button');b.type='button';b.setAttribute('aria-label','Oferta '+(k+1));b.addEventListener('click',function(){mostrar(k);reiniciar()});pontos.appendChild(b)});
}
function mostrar(n){
 var v=vivos();if(!v.length){car.parentNode.style.display='none';return}
 i=(n+v.length)%v.length;
 slides.forEach(function(s){s.classList.remove('ativo')});v[i].classList.add('ativo');
 if(pontos)[].slice.call(pontos.children).forEach(function(b,k){b.classList.toggle('on',k===i)});
 var setas=car.querySelectorAll('.seta');[].forEach.call(setas,function(b){b.style.display=v.length>1?'':'none'});
}
function reiniciar(){clearInterval(timer);timer=setInterval(function(){mostrar(i+1)},5000)}
window.mpSlideQuebrado=function(img){var s=img.closest('.destaque');if(!s)return;var era=s.classList.contains('ativo');s.classList.add('quebrado');montarPontos();mostrar(era?i:Math.min(i,vivos().length-1))};
car.querySelector('.ant').addEventListener('click',function(){mostrar(i-1);reiniciar()});
car.querySelector('.prox').addEventListener('click',function(){mostrar(i+1);reiniciar()});
car.addEventListener('mouseenter',function(){clearInterval(timer)});
car.addEventListener('mouseleave',reiniciar);
var x0=null;
car.addEventListener('touchstart',function(ev){x0=ev.touches[0].clientX},{passive:true});
car.addEventListener('touchend',function(ev){if(x0===null)return;var dx=ev.changedTouches[0].clientX-x0;if(Math.abs(dx)>40){mostrar(dx<0?i+1:i-1);reiniciar()}x0=null});
montarPontos();mostrar(0);reiniciar();
})();
(function(){
var cards=[].slice.call(document.querySelectorAll('#grade .card'));
if(!cards.length)return;
var q=document.getElementById('q'),ord=document.getElementById('ord'),vazio=document.getElementById('vazio');
var grade=document.getElementById('grade'),mais=document.getElementById('mais'),cont=document.getElementById('cont');
var lojaChips=[].slice.call(document.querySelectorAll('.loja-chip')),catChips=[].slice.call(document.querySelectorAll('.cat-chip'));
var PASSO=60,limite=PASSO,loja='',cat='';
window.mpRefiltrar=function(){cards=cards.filter(function(c){return !c.classList.contains('quebrado')});aplicar(false)};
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

# Categorias do site.
# Como funciona: primeiro olhamos o NOME do produto (é o que diz o que ele é de
# verdade). Só se o nome não bater com nada é que usamos a categoria que a loja
# informa. Antes, a categoria da loja vinha junto e "ganhava" do nome: por isso
# uma bicicleta da Friopeças (loja de "Eletrodomésticos") ia parar em Eletros.
# As palavras são comparadas sem acento e também valem no plural (cadeira/cadeiras).
# A primeira regra que bater vale, então a ordem importa.

# Lojas que só vendem um tipo de produto: a categoria vem direto da loja.
LOJA_CATEGORIA = {
    "livrarias curitiba": "Livros",
    "toymania": "Brinquedos",
    "candide": "Brinquedos",
    "promofarma": "Beleza e Saúde",
    "vapza alimentos": "Alimentos",
    "amakha paris": "Beleza e Saúde",
    "nutribullet": "Eletrodomésticos",
    "hunter fan": "Eletrodomésticos",
}

# Regras que precisam vir antes das outras.
ANTES = [
    # "Gamer" sempre é Games (ex.: "Gabinete Gamer Aquário" não é de peixe, "Cadeira Gamer" não é móvel).
    ("Games", ["gamer"]),
    # Construção com nome enganoso (ex.: "Massa Corrida" não é esporte; "Conjunto de Interruptores" não é roupa).
    ("Ferramentas", ["massa corrida", "interruptor", "tomada", "disjuntor", "eletroduto"]),
    # Roupas antes de beleza: "Vestido ... Creme" é a cor creme, não um creme de pele.
    ("Moda", ["vestido", "blusa", "camiseta", "calca", "saia", "jaqueta", "cardigan", "regata", "cropped",
              "macacao", "bermuda", "pijama"]),
    # "Azeite ... PET 500ml" é a garrafa PET, não produto de animal.
    ("Alimentos", ["azeite"]),
    # Peças e acessórios do liquidificador NutriBullet / Magic Bullet são da cozinha, não "temperos" nem "labial".
    ("Eletrodomésticos", ["nutribullet", "magic bullet"]),
    # Móveis e luminárias (ex.: "Torre Quente para Microondas" é móvel; "Arandela Xbox" é luminária).
    ("Casa", ["torre quente", "arandela", "luminaria", "lampada", "plafon", "pendente", "guarda roupa",
              "roupeiro", "armario", "balcao", "estante", "rack", "painel para tv", "cadeira", "cadeiras plasticas",
              "cuba", "torneira", "puff"]),
    # Brinquedos com nome de outras coisas (ex.: "Carro de Controle Remoto", "Boneco FIFA").
    ("Brinquedos", ["controle remoto", "boneco", "boneca", "funko", "hot wheels", "lego", "playset",
                    "brinquedo", "pelucia", "triciclo", "patinete infantil"]),
    ("Pets", ["racao", "pet", "cachorro", "caes", "gato", "coleira", "arranhador", "caminha", "petisco",
              "aquario", "areia sanitaria", "areia para gato", "comedouro", "tapete higienico"]),
    ("Beleza e Saúde", ["comprimido", "capsula", "capsulas", "generico", "cmp", "drageas", "xarope", "pomada",
                        "gotas", "spray nasal", "solucao oftalmica", "sol oft", "nutridrink", "sombra", "paleta",
                        "iluminador", "labial", "lip oil", "lip balm", "gloss", "rimel", "esmalte", "base liquida",
                        "blush", "batom", "delineador", "delineadora", "facial", "serum", "make", "maquiagem",
                        "skincare", "acido hialuronico", "acne", "antiacne", "labios", "oceane", "espinha", "capilar", "shampoo", "condicionador",
                        "perfume", "colonia", "body splash", "hidratante", "desodorante", "protetor solar",
                        "creme facial", "creme hidratante", "creme dental", "creme para", "secador", "chapinha", "prancha alisadora", "escova de cabelo", "cabelo", "whey",
                        "protein", "proteina", "creatina", "vitamina", "suplemento"]),
]

CATEGORIAS = [
    ("Games", ["gamer", "ps5", "ps4", "playstation", "xbox", "nintendo", "console", "joystick", "gamepad", "controle sem fio", "headset",
               "fifa", "ea sports", "jogo ps", "jogo xbox", "mousepad", "mouse pad", "desk mat", "water cooler"]),
    ("Informática", ["notebook", "ssd", "hd externo", "monitor", "computador", "pc", "impressora", "roteador",
                     "webcam", "teclado", "mouse", "memoria ram", "placa de video", "placa mae", "processador",
                     "hardware", "pendrive", "gabinete", "fonte atx", "cooler"]),
    ("Celulares", ["celular", "smartphone", "iphone", "galaxy", "smartwatch", "carregador", "capinha",
                   "power bank", "powerbank"]),
    ("TV e Som", ["smart tv", "televisao", "tv", "caixa de som", "soundbar", "fone", "headphone",
                  "home theater"]),
    ("Esportes", ["chuteira", "bola", "futebol", "society", "futsal", "meiao", "camisa de time", "bicicleta",
                  "bike", "ciclismo", "capacete", "boxe", "raquete", "halter", "anilha", "academia", "corrida",
                  "esportivo", "esportiva", "esporte", "basquete", "volei", "natacao", "caneleira",
                  "luva de goleiro", "luva campo", "tornozeleira", "joelheira", "patins", "skate", "kimono", "yoga", "squeeze", "tenis de corrida"]),
    ("Eletrodomésticos", ["ar condicionado", "air fryer", "airfryer", "fritadeira", "liquidificador", "blender",
                          "cafeteira", "aspirador", "ventilador", "climatizador", "micro ondas", "microondas",
                          "geladeira", "refrigerador", "freezer", "frigobar", "bebedouro", "maquina de gelo",
                          "fogao", "cooktop", "forno", "lavadora de roupa", "lavadora de roupas", "maquina de lavar",
                          "lava loucas", "lava e seca", "secadora", "batedeira", "processador de alimentos",
                          "centrifuga", "extrator de suco", "juicer", "mixer", "panela eletrica", "sanduicheira",
                          "torradeira", "ferro de passar", "purificador", "umidificador", "aquecedor"]),
    ("Ferramentas", ["furadeira", "parafusadeira", "ferramenta", "serra", "serrote", "esmerilhadeira",
                     "lixadeira", "andaime", "escada", "trena", "alicate", "chave de", "jogo de chaves",
                     "soquete", "martelo", "compressor", "regulador de pressao", "regulador pressao",
                     "lavadora de alta pressao", "espigao", "engate", "mangueira", "massa corrida", "tinta",
                     "rolo de pintura", "pincel", "argamassa", "rejunte", "cimento", "parafuso", "bucha",
                     "broca", "disco de corte", "nivel", "solda", "macaco hidraulico", "bomba", "gerador",
                     "construcao", "eletrica", "disjuntor", "fita isolante", "cadeado", "sirene"]),
    ("Brinquedos", ["carrinho", "quebra cabeca", "jogo de tabuleiro", "fun divirta se", "massinha",
                    "play doh", "mattel", "hasbro", "infantil musical", "brinquedos"]),
    ("Moda", ["camiseta", "camisa", "tenis", "calca", "bermuda", "vestido", "jaqueta", "moletom", "cardigan",
              "sueter", "conjunto", "sapato", "sandalia", "bota", "short", "shorts", "blusa", "saia", "roupa",
              "fashion", "moda", "meia", "cueca", "calcinha", "sutia", "pijama", "bolsa", "mochila", "bone",
              "chinelo", "regata", "jeans", "cropped", "t shirt", "polo", "legging", "macacao", "body",
              "carteira", "cinto", "oculos", "relogio"]),
    ("Casa", ["panela", "frigideira", "assadeira", "cama", "mesa", "banho", "toalha", "travesseiro", "colchao",
              "organizador", "organizadora", "pote", "lixeira", "decoracao", "sofa", "cadeira", "poltrona",
              "cozinha", "talher", "faqueiro", "copo", "xicara", "prato", "garrafa", "garrafa termica",
              "casa", "moveis", "lencol", "edredom", "tapete", "cortina", "almofada", "espelho", "cesto",
              "tampa de vidro", "anel de vedacao", "utensilio"]),
    ("Alimentos", ["arroz", "feijao", "graos", "cafe", "cha", "chocolate", "biscoito", "food", "alimento",
                   "tempero", "azeite", "legume", "legumes", "seleta", "molho"]),
    ("Livros", ["livro", "edicao", "historias", "entertainment", "revista", "quadrinho"]),
]

# Ordem dos botões de categoria no topo do site.
ORDEM_CATEGORIAS = ["Pets", "Games", "Informática", "Celulares", "TV e Som", "Eletrodomésticos", "Ferramentas",
                    "Esportes", "Beleza e Saúde", "Brinquedos", "Moda", "Casa", "Alimentos", "Livros"]

# Quando o nome não diz nada, a categoria informada pela loja decide.
CATEGORIA_DA_LOJA = [
    ("Beleza e Saúde", ["remedio", "cosmetico", "perfumaria", "beleza", "saude", "farmacia"]),
    ("Pets", ["pet"]),
    ("Games", ["gamer", "games"]),
    ("Informática", ["hardware", "informatica", "technology", "tecnologia"]),
    ("Esportes", ["esporte", "esportes", "fitness"]),
    ("Eletrodomésticos", ["eletrodomestico", "ar condicionado"]),
    ("Ferramentas", ["construcao", "ferramenta"]),
    ("Brinquedos", ["brinquedo"]),
    ("Moda", ["roupa", "moda", "fashion", "calcado"]),
    ("Casa", ["casa", "decoracao", "cozinha", "moveis", "sala", "organizacao", "lixeira"]),
    ("Alimentos", ["food", "alimento"]),
    ("Livros", ["livro", "entertainment"]),
]


def _texto_busca(texto):
    return " " + re.sub(r"[^a-z0-9]+", " ", _sem_acento(texto or "")) + " "


def _bate(texto, palavras):
    for w in palavras:
        base = re.sub(r"[^a-z0-9]+", " ", w).strip()
        if re.search(r" " + re.escape(base) + r"(s|es)? ", texto):
            return True
    return False


def _por_regras(texto, regras):
    for nome, palavras in regras:
        if _bate(texto, palavras):
            return nome
    return None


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
    nome = _texto_busca(p.get("nome", ""))
    if re.search(r" \d+ ?mg ", nome) or re.search(r"\d mg ", nome):
        return "Beleza e Saúde"
    return (_por_regras(nome, ANTES + CATEGORIAS)
            or _por_regras(_texto_busca(p.get("categoria")), CATEGORIA_DA_LOJA)
            or "Outros")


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


def _foto(p, cls_carregar="lazy", ao_falhar="this.style.display='none'"):
    if not p.get("imagem"):
        return ""
    return (f'<img src="{e(p["imagem"])}" alt="{e(p["nome"])}" loading="{cls_carregar}" '
            f'referrerpolicy="no-referrer" onerror="{ao_falhar}">')


# Se a foto de um card não abrir no navegador do visitante, o card some da grade
# (segunda proteção, além da verificação que o robô faz antes de montar o site).
FALHA_CARD = ("this.style.display='none';var c=this.closest('.card');"
              "if(c){c.classList.add('quebrado');c.style.display='none';"
              "if(window.mpRefiltrar)window.mpRefiltrar()}")
FALHA_SLIDE = "this.style.display='none';if(window.mpSlideQuebrado)window.mpSlideQuebrado(this)"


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
<a class="foto" href="{pagina}">{_foto(p, ao_falhar=FALHA_CARD)}{off}</a>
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


MAX_SLIDES = 8  # quantas ofertas giram no banner do topo


def _escolher_destaques(produtos):
    """Escolhe as ofertas do banner: a melhor de cada categoria, para variar os assuntos."""
    candidatos = [p for p in produtos if p.get("imagem") and desconto_pct(p) >= 10 and p.get("link") and not e_remedio(p)]
    if not candidatos:
        return []
    hoje = dt.date.today().toordinal()
    por_cat = {}
    for p in sorted(candidatos, key=lambda p: -desconto_pct(p)):
        por_cat.setdefault(categoria_de(p), []).append(p)
    escolhidos = []
    for cat, lista in por_cat.items():
        top = lista[:5]
        escolhidos.append(top[hoje % len(top)])  # troca um pouco a cada dia
    escolhidos.sort(key=lambda p: -desconto_pct(p))
    # Se tiver poucas categorias, completa com os maiores descontos de lojas diferentes.
    usados = {p["id"] for p in escolhidos}
    lojas = {nome_loja(p) for p in escolhidos}
    for p in sorted(candidatos, key=lambda p: -desconto_pct(p)):
        if len(escolhidos) >= MAX_SLIDES:
            break
        if p["id"] not in usados and nome_loja(p) not in lojas:
            escolhidos.append(p)
            usados.add(p["id"])
            lojas.add(nome_loja(p))
    escolhidos = escolhidos[:MAX_SLIDES]
    # Começa por uma diferente a cada dia.
    k = hoje % len(escolhidos)
    return escolhidos[k:] + escolhidos[:k]


def _slide(p, historico, primeiro):
    d = desconto_pct(p)
    _, _, e_menor = resumo_historico(historico, p)
    tags = f'<span class="tag menor">Menor preço que vimos</span>' if e_menor else ""
    carregar = "eager" if primeiro else "lazy"
    return f"""<div class="destaque{' ativo' if primeiro else ''}">
<a class="foto" href="{caminho_produto(p)}">{_foto(p, carregar, FALHA_SLIDE)}</a>
<div class="info">
<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="selo-dia">OFERTA DO DIA</span><span class="nota">{e(nome_loja(p))} · {e(categoria_de(p))}</span></div>
<h1 class="titulo"><a href="{caminho_produto(p)}">{e(p['nome'])}</a></h1>
<div class="precos"><span class="riscado" style="font-size:16px">{dinheiro(p['preco_lista'])}</span><span class="preco-grande">{dinheiro(p['preco'])}</span><span class="pct">-{d}%</span></div>
{('<div style="display:flex;gap:10px;flex-wrap:wrap">' + tags + '</div>') if tags else ''}
<div><a class="btn" style="font-size:16px;padding:14px 28px" href="{e(p['link'])}" target="_blank" rel="sponsored nofollow noopener">Ver oferta na loja</a></div>
</div></div>"""


def _mercado_livre(cfg):
    """Faixa com o link da lista de ofertas do Mercado Livre (o link fica no config.json)."""
    link = (cfg.get("mercadolivre_lista") or "").strip()
    if not link:
        return ""
    return f"""<section class="ml" aria-label="Ofertas no Mercado Livre">
<div class="txt"><span class="icone"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#2D3277" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/></svg></span>
<div><b class="titulo">Mais ofertas no Mercado Livre</b><small>Uma lista de produtos escolhidos por nós, com a entrega e a garantia do Mercado Livre.</small></div></div>
<a class="btn-ml" href="{e(link)}" target="_blank" rel="sponsored nofollow noopener">Ver ofertas no Mercado Livre</a></section>"""


def _oferta_do_dia(produtos, historico):
    """Banner do topo: várias ofertas de categorias diferentes, trocando a cada 5 segundos."""
    destaques = _escolher_destaques(produtos)
    if not destaques:
        return ""
    slides = "\n".join(_slide(p, historico, i == 0) for i, p in enumerate(destaques))
    return f"""<section aria-label="Ofertas do dia" aria-roledescription="carrossel">
<div class="carrossel" id="carrossel">
{slides}
<button type="button" class="seta ant" aria-label="Oferta anterior">&#8249;</button>
<button type="button" class="seta prox" aria-label="Próxima oferta">&#8250;</button>
</div>
<div class="pontos" id="pontos"></div>
</section>"""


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

    ordem_cats = [c for c in ORDEM_CATEGORIAS if c in contagem_cat] + (["Outros"] if "Outros" in contagem_cat else [])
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
{_mercado_livre(cfg)}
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


NAVEGADOR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def _testar_foto(url):
    """Abre o comecinho da foto. Responde 'ok', 'ruim' (com certeza quebrada) ou 'duvida' (não deu para saber)."""
    if not url or not url.startswith("http"):
        return "ruim"
    req = urllib.request.Request(url, headers={"User-Agent": NAVEGADOR, "Range": "bytes=0-2047",
                                               "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            tipo = (r.headers.get("Content-Type") or "").lower()
            dados = r.read(2048)
            if tipo.startswith("image/"):
                return "ok" if len(dados) > 100 else "ruim"
            # Alguns servidores não dizem o tipo: confere pelo começo do arquivo.
            if dados[:3] == b"\xff\xd8\xff" or dados[:8] == b"\x89PNG\r\n\x1a\n" or dados[:4] in (b"RIFF", b"GIF8"):
                return "ok"
            return "ruim"  # veio uma página (HTML) em vez de foto
    except urllib.error.HTTPError as erro:
        return "duvida" if erro.code in (403, 429) else "ruim"
    except Exception:
        return "duvida"


def filtrar_sem_foto(produtos):
    """Tira do site os produtos cuja foto não abre (sem foto, link quebrado ou página no lugar da foto)."""
    urls = sorted({p.get("imagem") for p in produtos if p.get("imagem")})
    with ThreadPoolExecutor(max_workers=16) as ex:
        resultado = dict(zip(urls, ex.map(_testar_foto, urls)))
    ruins = [p for p in produtos if not p.get("imagem") or resultado.get(p["imagem"]) == "ruim"]
    if produtos and len(ruins) > len(produtos) * 0.5:
        # Mais da metade "quebrada" é sinal de problema na internet do robô, não nas fotos.
        print(f"Fotos: {len(ruins)} de {len(produtos)} falharam. Parece problema de rede; não tirei nenhum produto.")
        return produtos
    por_loja = {}
    for p in ruins:
        por_loja[nome_loja(p)] = por_loja.get(nome_loja(p), 0) + 1
    duvidas = sum(1 for v in resultado.values() if v == "duvida")
    print(f"Fotos: tirei {len(ruins)} produtos sem foto que abra. Por loja: {por_loja or 'nenhum'}."
          + (f" ({duvidas} fotos não responderam a tempo e ficaram no site.)" if duvidas else ""))
    ids_ruins = {p["id"] for p in ruins}
    return [p for p in produtos if p["id"] not in ids_ruins]


def gerar_site(cfg, produtos, historico, pasta="docs", exemplo=False):
    os.makedirs(pasta, exist_ok=True)
    if not exemplo and cfg.get("selecao", {}).get("verificar_fotos", True):
        produtos = filtrar_sem_foto(produtos)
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
