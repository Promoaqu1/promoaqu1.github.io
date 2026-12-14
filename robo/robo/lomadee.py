"""Cliente simples da API de afiliados da Lomadee (usa só a biblioteca padrão do Python).

Regras da API (conforme a documentação oficial):
- Chave enviada no cabeçalho x-api-key.
- GET /affiliate/products: máximo de 10 requisições por minuto.
- Limite geral: 60 requisições a cada 60 segundos.
- Ao exceder, a API devolve 429 com o cabeçalho Retry-After.
"""

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request


class ErroLomadee(Exception):
    """Erro ao falar com a Lomadee. A mensagem já vem em português."""

    def __init__(self, mensagem, status=None):
        super().__init__(mensagem)
        self.status = status


class Lomadee:
    def __init__(self, chave, base_url="https://api.lomadee.com.br", log=print):
        if not chave:
            raise ErroLomadee(
                "A chave da Lomadee não foi informada. Defina a variável LOMADEE_API_KEY."
            )
        self.chave = chave
        self.base_url = base_url.rstrip("/")
        self.log = log
        self._ultimo_por_tipo = {}
        self._ultimo_geral = 0.0
        # Pausas mínimas entre chamadas, para ficar abaixo dos limites.
        self.pausa_produtos = 6.5   # 10 por minuto
        self.pausa_geral = 1.2      # bem abaixo de 60 por minuto
        if os.environ.get("LOMADEE_SEM_PAUSA"):  # só para testes locais
            self.pausa_produtos = self.pausa_geral = 0

    # ------------------------------------------------------------------
    def _esperar(self, tipo):
        agora = time.monotonic()
        espera = self.pausa_geral - (agora - self._ultimo_geral)
        if tipo == "produtos":
            espera = max(
                espera,
                self.pausa_produtos - (agora - self._ultimo_por_tipo.get("produtos", 0.0)),
            )
        if espera > 0:
            time.sleep(espera)
        agora = time.monotonic()
        self._ultimo_geral = agora
        self._ultimo_por_tipo[tipo] = agora

    def _pedir(self, metodo, caminho, params=None, corpo=None, tipo="geral", tentativas=4):
        url = self.base_url + caminho
        if params:
            limpos = {k: v for k, v in params.items() if v is not None and v != ""}
            url += "?" + urllib.parse.urlencode(limpos)
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None

        ultimo_erro = None
        for tentativa in range(1, tentativas + 1):
            self._esperar(tipo)
            req = urllib.request.Request(url, data=dados, method=metodo)
            req.add_header("x-api-key", self.chave)
            req.add_header("Accept", "application/json")
            req.add_header("User-Agent", "promoaqui-robo/1.0")
            if dados is not None:
                req.add_header("Content-Type", "application/json")
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    texto = resp.read().decode("utf-8")
                    return json.loads(texto) if texto.strip() else None
            except urllib.error.HTTPError as e:
                corpo_erro = ""
                try:
                    corpo_erro = e.read().decode("utf-8", "replace")[:300]
                except Exception:
                    pass
                if e.code == 429:
                    espera = 20
                    try:
                        espera = int(e.headers.get("Retry-After", "20"))
                    except ValueError:
                        pass
                    espera = min(max(espera, 1), 90)
                    self.log(f"  Limite da API atingido; esperando {espera}s...")
                    time.sleep(espera)
                    ultimo_erro = ErroLomadee("Limite de requisições excedido (429).", 429)
                    continue
                if e.code in (401, 403):
                    raise ErroLomadee(
                        f"A Lomadee recusou a chave (erro {e.code}). Confira se a chave está "
                        "correta, se não expirou e se tem as permissões necessárias "
                        "(products:read, brands:read, shortener:write).",
                        e.code,
                    )
                if e.code >= 500:
                    time.sleep(3 * tentativa)
                    ultimo_erro = ErroLomadee(f"Erro no servidor da Lomadee ({e.code}).", e.code)
                    continue
                raise ErroLomadee(f"Pedido recusado ({e.code}): {corpo_erro}", e.code)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                time.sleep(3 * tentativa)
                ultimo_erro = ErroLomadee(f"Falha de conexão com a Lomadee: {e}")
                continue
        raise ultimo_erro or ErroLomadee("Falha desconhecida ao falar com a Lomadee.")

    # ------------------------------------------------------------------
    def marcas(self, max_paginas=30):
        """Lista as marcas disponíveis (nome, site, comissão)."""
        todas = []
        pagina = 1
        while pagina <= max_paginas:
            resp = self._pedir("GET", "/affiliate/brands", {"page": pagina, "limit": 20})
            dados = (resp or {}).get("data") or []
            if isinstance(dados, dict):
                dados = dados.get("items") or []
            todas.extend(d for d in dados if isinstance(d, dict))
            paginacao = (resp or {}).get("pagination") or (resp or {}).get("meta") or {}
            total_paginas = paginacao.get("totalPages")
            if len(dados) < 20 or (total_paginas and pagina >= total_paginas):
                break
            pagina += 1
        return todas

    def produtos(self, busca=None, ids_de_marcas=None, limite=40, pagina=1):
        """Busca produtos. Devolve a lista crua da API."""
        params = {
            "page": pagina,
            "limit": max(1, min(int(limite), 100)),
            "isAvailable": "true",
            "search": busca,
            "organizationIds": ",".join(ids_de_marcas) if ids_de_marcas else None,
        }
        resp = self._pedir("GET", "/affiliate/products", params, tipo="produtos")
        dados = (resp or {}).get("data") or []
        return [d for d in dados if isinstance(d, dict)]

    def gerar_link(self, id_marca, url_produto, mdasc=None, canal_nome=None):
        """Gera o link de afiliado para uma URL de produto.

        Devolve (link, motivo). Se não for possível gerar, link é None e motivo explica.
        """
        corpo = {"organizationId": id_marca, "type": "Custom", "url": url_produto}
        if mdasc:
            corpo["mdasc"] = mdasc
        try:
            resp = self._pedir("POST", "/affiliate/shortener/url", corpo=corpo)
        except ErroLomadee as e:
            if e.status in (400, 404, 422):
                return None, str(e)
            raise
        canais = resp if isinstance(resp, list) else ((resp or {}).get("data") or [])
        mensagens = []
        escolhido = None
        for canal in canais:
            if not isinstance(canal, dict):
                continue
            links = [x for x in (canal.get("shortUrls") or []) if isinstance(x, str) and x]
            if canal.get("message"):
                mensagens.append(str(canal["message"]))
            if not links:
                continue
            if canal_nome and canal.get("name") == canal_nome:
                return links[0], None
            if escolhido is None:
                escolhido = links[0]
        if escolhido:
            return escolhido, None
        return None, ("; ".join(mensagens) or "A Lomadee não devolveu nenhum link.")


# ----------------------------------------------------------------------
def _texto_simples(html, limite=280):
    if not html:
        return ""
    texto = re.sub(r"<[^>]+>", " ", str(html))
    texto = re.sub(r"&nbsp;", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) > limite:
        texto = texto[:limite].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
    return texto


def _melhor_opcao(produto):
    """Escolhe a variante disponível mais barata. Preços em centavos."""
    melhor = None
    for op in produto.get("options") or []:
        if not isinstance(op, dict) or op.get("available") is False:
            continue
        for pr in op.get("pricing") or []:
            if not isinstance(pr, dict):
                continue
            preco = pr.get("price")
            if not isinstance(preco, (int, float)) or preco <= 0:
                continue
            if melhor is None or preco < melhor[0]:
                melhor = (preco, pr.get("listPrice"), op)
    return melhor


def _para_centavos(valor, unidade):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return int(round(valor * 100)) if unidade == "reais" else int(round(valor))


def _limpar_url_imagem(url):
    """Páginas https bloqueiam imagens http (conteúdo misto): força https e arruma espaços."""
    if not isinstance(url, str):
        return None
    url = url.strip().replace(" ", "%20")
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    return url if url.startswith("https://") else None


def _parece_imagem(url):
    """Descarta endereços que são páginas (ex.: página do produto), não fotos."""
    from urllib.parse import urlparse
    caminho = urlparse(url).path.lower()
    if caminho.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif")):
        return True
    return "/arquivos/ids/" in caminho or "/img/" in caminho or "/image" in caminho


def normalizar_produto(p, marcas_por_id, unidade="reais"):
    """Converte um produto da API para o formato simples usado pelo site."""
    if not isinstance(p, dict) or p.get("available") is False:
        return None
    opcao = _melhor_opcao(p)
    if not opcao or not p.get("name") or not p.get("url") or p.get("id") is None:
        return None
    preco, preco_lista, op = opcao
    preco = _para_centavos(preco, unidade)
    preco_lista = _para_centavos(preco_lista, unidade)
    if not preco or preco <= 0:
        return None
    if preco_lista is None or preco_lista <= preco:
        preco_lista = None

    imagem = None
    for fonte in (p.get("images"), op.get("images")):
        for img in fonte or []:
            if isinstance(img, dict) and img.get("url"):
                imagem = _limpar_url_imagem(img["url"])
                if imagem and not _parece_imagem(imagem):
                    imagem = None
                if imagem:
                    break
        if imagem:
            break

    marca = marcas_por_id.get(p.get("organizationId"), {})
    comissao = (marca.get("commission") or {}).get("value")
    return {
        "id": str(p["id"]),
        "nome": " ".join(str(p["name"]).split()),
        "descricao": _texto_simples(p.get("description")),
        "url": p["url"],
        "imagem": imagem,
        "preco": preco,
        "preco_lista": preco_lista,
        "marca_id": p.get("organizationId"),
        "marca_nome": marca.get("name") or "Loja parceira",
        "marca_site": marca.get("site"),
        "categoria": marca.get("segment") or "",
        "comissao_pct": comissao if isinstance(comissao, (int, float)) else None,
        "atualizado_em": p.get("updatedAt"),
    }
