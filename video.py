"""Gera vídeos verticais (1080x1920) das melhores ofertas, para postar no TikTok.

Roda uma vez por dia. Precisa de Pillow e ffmpeg (o GitHub já tem ffmpeg).
Se algo falhar, o site e o Telegram NÃO são afetados: só os vídeos deixam de ser feitos.
"""

import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.request

W, H = 1080, 1920
BG = (12, 18, 32)
GREEN = (0, 214, 120)
ORANGE = (255, 138, 0)
WHITE = (255, 255, 255)
GRAY = (160, 170, 190)
VERMELHO = (255, 80, 80)

FONTES_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]
FONTES_REG = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]


def _pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
        return Image, ImageDraw, ImageFont
    except ImportError:
        return None


def _fonte(ImageFont, tamanho, negrito=True):
    for caminho in (FONTES_BOLD if negrito else FONTES_REG):
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    try:
        return ImageFont.load_default(tamanho)
    except TypeError:
        return ImageFont.load_default()


def dinheiro(centavos):
    valor = f"{centavos / 100:,.2f}"
    return "R$ " + valor.replace(",", "X").replace(".", ",").replace("X", ".")


def _slug(texto, n=40):
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()[:n].strip("-") or "produto"


def _desc(p):
    lista = p.get("preco_lista")
    if not lista or lista <= p["preco"]:
        return 0
    return round((lista - p["preco"]) * 100 / lista)


def _sem_acento(t):
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def baixar_foto(url, Image, tentativas=2):
    """Baixa a foto e devolve uma imagem RGB (fundo branco). None se não der."""
    for _ in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; PromoAquiBot)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                tipo = (r.headers.get("Content-Type") or "").lower()
                dados = r.read(8_000_000)
            if "image" not in tipo and not dados[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"RIFF"):
                return None
            img = Image.open(io.BytesIO(dados))
            img.load()
            if min(img.size) < 150:
                return None
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                fundo = Image.new("RGBA", img.size, (255, 255, 255, 255))
                fundo.alpha_composite(img)
                img = fundo
            return img.convert("RGB")
        except Exception:
            continue
    return None


def _quebrar(draw, texto, fonte, largura, max_linhas):
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if draw.textlength(teste, font=fonte) <= largura:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        while linhas[-1] and draw.textlength(linhas[-1] + "…", font=fonte) > largura:
            linhas[-1] = linhas[-1][:-1]
        linhas[-1] = linhas[-1].rstrip() + "…"
    return linhas


def _cenas(p, foto, cfg, Image, ImageDraw, ImageFont):
    """Devolve 4 imagens (uma por cena)."""
    F = lambda s, b=True: _fonte(ImageFont, s, b)
    nome_site = cfg.get("site_nome", "PromoAqui")

    def base():
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 14], fill=GREEN)
        d.text((60, 70), nome_site, font=F(48), fill=GREEN)
        d.rounded_rectangle([W - 300, 60, W - 60, 130], 18, outline=GRAY, width=3)
        d.text((W - 180, 95), "#publi", font=F(36), fill=GRAY, anchor="mm")
        return im, d

    def ctr(d, t, y, fonte, cor):
        d.text((W / 2, y), t, font=fonte, fill=cor, anchor="mm")

    def card_foto(im, y):
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([60, y, 1020, y + 560], 40, fill=(255, 255, 255))
        f = foto.copy()
        f.thumbnail((880, 500), Image.LANCZOS)
        im.paste(f, (540 - f.width // 2, y + 280 - f.height // 2))

    nome = p["nome"]
    desc = _desc(p)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    # 1: gancho
    im, d = base()
    ctr(d, "ACHADO DO DIA", 300, F(98), WHITE)
    card_foto(im, 450)
    linhas = _quebrar(tmp, nome, F(64), 940, 3)
    y = 1130
    for l in linhas:
        ctr(d, l, y, F(64), ORANGE)
        y += 85
    if desc >= 5:
        ctr(d, f"{desc}% de desconto", 1480, F(96), GREEN)
    else:
        ctr(d, dinheiro(p["preco"]), 1480, F(120), GREEN)
    c1 = im

    # 2: preço
    im, d = base()
    linhas = _quebrar(tmp, nome, F(60), 940, 2)
    y = 240
    for l in linhas:
        ctr(d, l, y, F(60), WHITE)
        y += 80
    card_foto(im, 450)
    if desc >= 5:
        ctr(d, dinheiro(p["preco_lista"]), 1150, F(70, False), GRAY)
        larg = d.textlength(dinheiro(p["preco_lista"]), font=F(70, False))
        d.line([W / 2 - larg / 2, 1150, W / 2 + larg / 2, 1150], fill=VERMELHO, width=8)
        ctr(d, dinheiro(p["preco"]), 1300, F(150), GREEN)
        d.rounded_rectangle([W / 2 - 170, 1410, W / 2 + 170, 1520], 55, fill=ORANGE)
        ctr(d, f"-{desc}%", 1465, F(80), BG)
    else:
        ctr(d, "por apenas", 1180, F(64, False), GRAY)
        ctr(d, dinheiro(p["preco"]), 1330, F(160), GREEN)
    ctr(d, p.get("marca_nome") or "", 1650, F(52, False), GRAY)
    c2 = im

    # 3: aviso
    im, d = base()
    ctr(d, "Preço visto hoje", 780, F(100), WHITE)
    ctr(d, "e pode mudar a qualquer", 930, F(56, False), GRAY)
    ctr(d, "momento. Confira na loja.", 1010, F(56, False), GRAY)
    ctr(d, "Publicidade · link de afiliado", 1250, F(52), ORANGE)
    c3 = im

    # 4: chamada
    im, d = base()
    ctr(d, "Quer ver mais", 760, F(100), WHITE)
    ctr(d, "ofertas como essa?", 900, F(100), WHITE)
    d.rounded_rectangle([140, 1100, W - 140, 1280], 50, fill=GREEN)
    ctr(d, "LINK NA BIO", 1190, F(100), BG)
    ctr(d, nome_site, 1420, F(64), GREEN)
    c4 = im
    return [c1, c2, c3, c4]


def _codificar(cenas, duracoes, destino):
    """Uma imagem -> um trecho de vídeo (com fade); junta tudo num mp4."""
    pasta = tempfile.mkdtemp(prefix="promoaqui_video_")
    try:
        trechos = []
        for i, (img, dur) in enumerate(zip(cenas, duracoes), 1):
            png = os.path.join(pasta, f"s{i}.png")
            img.save(png)
            saida = os.path.join(pasta, f"c{i}.mp4")
            fim = max(dur - 0.25, 0)
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", png,
                   "-vf", f"format=yuv420p,loop=-1:1,trim=duration={dur},fade=in:0:8,fade=out:st={fim}:d=0.25",
                   "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", saida]
            subprocess.run(cmd, check=True, timeout=120)
            trechos.append(saida)
        lista = os.path.join(pasta, "lista.txt")
        with open(lista, "w") as f:
            for t in trechos:
                f.write(f"file '{t}'\n")
        tmp_final = destino + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista,
                        "-c", "copy", "-an", tmp_final], check=True, timeout=120)
        os.replace(tmp_final, destino)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def _legenda(p, cfg):
    nome = p["nome"]
    desc = _desc(p)
    extra = f" ({desc}% de desconto)" if desc >= 5 else ""
    return (f"Achado de hoje: {nome} por {dinheiro(p['preco'])}{extra} 🔥 "
            f"Preço visto hoje, pode mudar. Link na bio. #publi #promoção #oferta #achadinhos")


def escolher(produtos, cfg, estado, hoje):
    vcfg = cfg.get("videos", {})
    prior = [_sem_acento(x) for x in vcfg.get("palavras_prioridade", [])]
    repetir = vcfg.get("repetir_apos_dias", 7)
    usados = estado.get("usados", {})
    min_desc = vcfg.get("desconto_minimo_pct", 10)
    lojas = [_sem_acento(x) for x in vcfg.get("somente_lojas", []) if x]
    cands = []
    for p in produtos:
        if lojas and not any(x in _sem_acento(p.get("marca_nome") or "") for x in lojas):
            continue
        if not p.get("imagem"):
            continue
        desc = _desc(p)
        if vcfg.get("exigir_desconto", False) and desc < min_desc:
            continue
        ult = usados.get(p["id"])
        if ult and (hoje - dt.date.fromisoformat(ult)).days < repetir:
            continue
        nome = _sem_acento(p["nome"])
        tema = 1 if any(x in nome for x in prior) else 0
        cands.append((tema, desc, p))
    cands.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return [p for _, _, p in cands]


def gerar_videos(cfg, produtos, raiz, hoje=None):
    vcfg = cfg.get("videos", {})
    if not vcfg.get("ativo"):
        return []
    modulos = _pil()
    if not modulos:
        print("Vídeos: Pillow não está instalado, pulei.")
        return []
    if not shutil.which("ffmpeg"):
        print("Vídeos: ffmpeg não encontrado, pulei.")
        return []
    Image, ImageDraw, ImageFont = modulos
    hoje = hoje or dt.date.today()
    pasta_base = os.path.join(raiz, vcfg.get("pasta", "videos"))
    arq_estado = os.path.join(raiz, "data", "videos_estado.json")
    try:
        with open(arq_estado, encoding="utf-8") as f:
            estado = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        estado = {}
    if estado.get("ultima_data") == hoje.isoformat() and not os.environ.get("VIDEOS_FORCAR"):
        print("Vídeos: já gerei os de hoje, pulei.")
        return []

    quantos = vcfg.get("por_dia", 5)
    pasta_dia = os.path.join(pasta_base, hoje.isoformat())
    os.makedirs(pasta_dia, exist_ok=True)
    feitos, legendas = [], []
    for p in escolher(produtos, cfg, estado, hoje):
        if len(feitos) >= quantos:
            break
        foto = baixar_foto(p["imagem"], Image)
        if foto is None:
            print(f"  Vídeo: sem foto utilizável, pulei: {p['nome'][:50]}")
            continue
        destino = os.path.join(pasta_dia, f"{len(feitos) + 1:02d}-{_slug(p['nome'])}.mp4")
        try:
            cenas = _cenas(p, foto, cfg, Image, ImageDraw, ImageFont)
            _codificar(cenas, [3, 4, 3, 3], destino)
        except Exception as erro:
            print(f"  Vídeo: falhou para '{p['nome'][:40]}': {erro}")
            continue
        feitos.append(p)
        legendas.append(f"{os.path.basename(destino)}\n{_legenda(p, cfg)}\n")
        print(f"  Vídeo pronto: {os.path.basename(destino)}")

    if feitos:
        with open(os.path.join(pasta_dia, "legendas.txt"), "w", encoding="utf-8") as f:
            f.write("Legendas sugeridas (confira o preço na loja antes de postar):\n\n" + "\n".join(legendas))
        usados = estado.get("usados", {})
        for p in feitos:
            usados[p["id"]] = hoje.isoformat()
        estado["usados"] = usados
        estado["ultima_data"] = hoje.isoformat()
        os.makedirs(os.path.dirname(arq_estado), exist_ok=True)
        with open(arq_estado, "w", encoding="utf-8") as f:
            json.dump(estado, f, indent=1, sort_keys=True)
        # Mantém só os últimos dias, para o repositório não crescer.
        manter = vcfg.get("guardar_dias", 3)
        for nome in os.listdir(pasta_base):
            try:
                d = dt.date.fromisoformat(nome)
            except ValueError:
                continue
            if (hoje - d).days >= manter:
                shutil.rmtree(os.path.join(pasta_base, nome), ignore_errors=True)
    else:
        print("Vídeos: nenhuma oferta com foto utilizável hoje.")
        shutil.rmtree(pasta_dia, ignore_errors=True)
    return feitos
