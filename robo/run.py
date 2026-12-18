"""Roda tudo: busca produtos, gera links, monta o site e posta no Telegram.

Uso:
  python -m robo.run --exemplo        (dados fictícios, não precisa de chave)
  python -m robo.run                  (modo real: precisa de LOMADEE_API_KEY)
  python -m robo.run --sem-telegram   (não posta no Telegram)
  python -m robo.run --simular-telegram  (mostra as mensagens, sem enviar)
"""

import argparse
import datetime as dt
import json
import os
import sys
import time

from . import envio_telegram, selecao, site, video
from .dados_exemplo import produtos_exemplo
from .lomadee import ErroLomadee, Lomadee, normalizar_produto

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Lojas que estão ativas hoje na Lomadee (preenchido a cada rodada).
MARCAS_ATIVAS = set()


def ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return padrao


def salvar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1, sort_keys=True)


def hoje_brasilia():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()


def varrer_catalogo(cfg, api, brutos):
    """Percorre o catálogo da Lomadee página por página e junta tudo em `brutos` (por id)."""
    ccfg = cfg.get("catalogo", {})
    max_paginas = ccfg.get("max_paginas", 150)
    max_seg = ccfg.get("max_minutos", 18) * 60
    por_pagina = 100
    inicio = time.monotonic()
    novos = 0
    for pagina in range(1, max_paginas + 1):
        if time.monotonic() - inicio > max_seg:
            print(f"  Varredura: parei por tempo na página {pagina}.")
            break
        try:
            lista = api.produtos(limite=por_pagina, pagina=pagina)
        except ErroLomadee as erro:
            if erro.status in (401, 403):
                raise
            print(f"  Varredura: parei na página {pagina} ({erro}).")
            break
        if not lista:
            print(f"  Varredura: fim do catálogo na página {pagina}.")
            break
        for p in lista:
            pid = str(p.get("id"))
            if pid not in brutos:
                brutos[pid] = p
                novos += 1
        if pagina % 10 == 0:
            print(f"  Varredura: {pagina} páginas, {novos} produtos novos até agora.")
        if len(lista) < por_pagina:
            break
    print(f"  Varredura completa: {novos} produtos além das buscas.")


def buscar_produtos_reais(cfg, api, pasta_dados, varrer=False):
    print("Buscando marcas...")
    marcas = api.marcas()
    marcas_por_id = {m["id"]: m for m in marcas if m.get("id")}
    print(f"  {len(marcas_por_id)} marcas encontradas.")
    MARCAS_ATIVAS.clear()
    MARCAS_ATIVAS.update(marcas_por_id)

    lcfg = cfg["lomadee"]
    brutos = {}
    termos = lcfg.get("termos_de_busca") or [None]
    for termo in termos:
        print(f"Buscando produtos: {termo or '(sem filtro)'}")
        try:
            lista = api.produtos(
                busca=termo,
                ids_de_marcas=lcfg.get("ids_de_marcas") or None,
                limite=lcfg.get("produtos_por_busca", 40),
            )
        except ErroLomadee as erro:
            if erro.status in (401, 403):
                raise
            print(f"  Pulei '{termo}': {erro}")
            continue
        print(f"  {len(lista)} produtos.")
        for p in lista:
            brutos[str(p.get("id"))] = p

    if varrer:
        print("Varrendo o catálogo inteiro...")
        varrer_catalogo(cfg, api, brutos)

    produtos = []
    for p in brutos.values():
        n = normalizar_produto(p, marcas_por_id, lcfg.get("unidade_preco", "reais"))
        if n:
            produtos.append(n)
    # Ajuda a diagnosticar fotos que não carregam: mostra 1 endereço de foto por loja.
    vistas = set()
    for n in produtos:
        if n["marca_nome"] not in vistas:
            vistas.add(n["marca_nome"])
            print(f"  Foto de exemplo ({n['marca_nome']}): {n.get('imagem')}")
    return produtos


def garantir_links(cfg, api, produtos, links, mdasc, limite_novos=150):
    """Preenche p['link']. Usa cache para não gastar requisições à toa."""
    lcfg = cfg["lomadee"]
    novos = 0
    sem_link = []
    for p in produtos:
        chave = f"{p['id']}|{mdasc}"
        em_cache = links.get(chave)
        if em_cache is None and novos < limite_novos:
            link, motivo = api.gerar_link(p["marca_id"], p["url"], mdasc, lcfg.get("canal_nome") or None)
            novos += 1
            em_cache = {"link": link, "motivo": motivo, "data": dt.date.today().isoformat()}
            links[chave] = em_cache
        # Tenta de novo links que falharam há mais de 7 dias.
        if em_cache and not em_cache.get("link"):
            dias = (dt.date.today() - dt.date.fromisoformat(em_cache["data"])).days
            if dias >= 7 and novos < limite_novos:
                link, motivo = api.gerar_link(p["marca_id"], p["url"], mdasc, lcfg.get("canal_nome") or None)
                novos += 1
                em_cache = {"link": link, "motivo": motivo, "data": dt.date.today().isoformat()}
                links[chave] = em_cache
        if em_cache and em_cache.get("link"):
            p["link"] = em_cache["link"]
        else:
            sem_link.append(p)
    return [p for p in produtos if p.get("link")], sem_link


def principal():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exemplo", action="store_true", help="usa dados fictícios")
    ap.add_argument("--sem-telegram", action="store_true")
    ap.add_argument("--simular-telegram", action="store_true")
    ap.add_argument("--sem-videos", action="store_true")
    ap.add_argument("--saida", default=os.path.join(RAIZ, "docs"), help="pasta do site")
    args = ap.parse_args()

    cfg = ler_json(os.path.join(RAIZ, "config.json"), None)
    if not cfg:
        sys.exit("Não encontrei o config.json.")
    pasta_dados = os.path.join(RAIZ, "data")
    historico = ler_json(os.path.join(pasta_dados, "historico_v2.json"), {})
    links = ler_json(os.path.join(pasta_dados, "links.json"), {})
    postados = ler_json(os.path.join(pasta_dados, "postados.json"), {})

    estado_cat = ler_json(os.path.join(pasta_dados, "catalogo_estado.json"), {})
    vitrine = ler_json(os.path.join(pasta_dados, "vitrine.json"), [])
    hoje = hoje_brasilia()
    quer_varrer = bool(cfg.get("catalogo", {}).get("varredura_completa")) and (
        estado_cat.get("ultima_varredura") != hoje.isoformat() or os.environ.get("FORCAR_VARREDURA")
    )

    api = None
    if args.exemplo:
        print("MODO EXEMPLO: usando dados fictícios.")
        todos = produtos_exemplo()
        historico = {}  # não suja o histórico real
    else:
        try:
            base = os.environ.get("LOMADEE_BASE_URL") or cfg["lomadee"]["base_url"]
            api = Lomadee(os.environ.get("LOMADEE_API_KEY", "").strip(), base)
            todos = buscar_produtos_reais(cfg, api, pasta_dados, varrer=quer_varrer)
            if vitrine and not quer_varrer:
                ids_novos = {p["id"] for p in todos}
                todos += [p for p in vitrine if p["id"] not in ids_novos]
        except ErroLomadee as erro:
            sys.exit(f"ERRO: {erro}\nO site NÃO foi alterado.")
        if MARCAS_ATIVAS:
            # Produto de loja que saiu da Lomadee (ou desativou o programa) tem link que não funciona
            # ("brand is disabled"). No site essas apareciam como "Outras lojas". Ficam de fora.
            antes = len(todos)
            todos = [p for p in todos if p.get("marca_id") in MARCAS_ATIVAS]
            if antes != len(todos):
                print(f"  Tirei {antes - len(todos)} produtos de lojas desativadas na Lomadee.")
        if not todos:
            sys.exit("Nenhum produto utilizável foi encontrado. O site NÃO foi alterado.")
        print(f"{len(todos)} produtos utilizáveis no total.")

    selecao.neutralizar_descontos_suspeitos(todos, cfg["selecao"].get("desconto_maximo_pct", 80))
    if not args.exemplo:
        # Não gasta vaga do site com produtos cujo link a Lomadee já recusou (tenta de novo após 7 dias).
        mdasc = cfg["lomadee"].get("mdasc_site")
        bloqueados = set()
        for chave, v in links.items():
            pid, _, md = chave.partition("|")
            if md == (mdasc or "") and not v.get("link"):
                if (hoje - dt.date.fromisoformat(v["data"])).days < 7:
                    bloqueados.add(pid)
        todos = [p for p in todos if p["id"] not in bloqueados]
    escolhidos = selecao.selecionar(todos, cfg, hoje)
    selecionados = list(escolhidos)  # antes de filtrar por link
    selecao.atualizar_historico(historico, escolhidos)

    if not args.exemplo:
        try:
            print("Gerando links de afiliado...")
            com_link, sem_link = garantir_links(cfg, api, escolhidos, links, cfg["lomadee"].get("mdasc_site"),
                                                  limite_novos=cfg["lomadee"].get("links_novos_por_execucao", 150))
        except ErroLomadee as erro:
            sys.exit(f"ERRO ao gerar links: {erro}\nO site NÃO foi alterado.")
        if sem_link:
            print(f"  {len(sem_link)} produtos sem link por enquanto (entram nas próximas rodadas, ou a loja não libera link).")
        if not com_link:
            sys.exit("Nenhum produto conseguiu link de afiliado. O site NÃO foi alterado.")
        escolhidos = com_link

    print(f"Montando o site com {len(escolhidos)} ofertas...")
    site.gerar_site(cfg, escolhidos, historico, pasta=args.saida, exemplo=args.exemplo)

    # -------------------------------------------------------------- Vídeos
    if not args.exemplo and not args.sem_videos:
        try:
            video.gerar_videos(cfg, escolhidos, RAIZ)
        except Exception as erro:  # vídeo nunca pode derrubar o site
            print(f"Vídeos: erro inesperado, pulei ({erro}).")

    # ------------------------------------------------------------ Telegram
    tg = cfg.get("telegram", {})
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    quer_tg = tg.get("ativo") and not args.sem_telegram
    if quer_tg and (args.simular_telegram or (token and chat)):
        para_postar = envio_telegram.escolher_para_postar(escolhidos, postados, tg)
        print(f"Telegram: {len(para_postar)} ofertas para postar.")
        for p in para_postar:
            link_tg = p.get("link")
            if api is not None:
                try:
                    l2, _ = api.gerar_link(p["marca_id"], p["url"], cfg["lomadee"].get("mdasc_telegram"),
                                           cfg["lomadee"].get("canal_nome") or None)
                    link_tg = l2 or link_tg
                except ErroLomadee:
                    pass
            ok = envio_telegram.postar(token, chat, p, link_tg, cfg["aviso_publicidade"],
                                       simular=args.simular_telegram or args.exemplo)
            if ok and not (args.simular_telegram or args.exemplo):
                postados[p["id"]] = {"data": dt.date.today().isoformat(), "preco": p["preco"]}
    elif quer_tg:
        print("Telegram: sem TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID, pulei.")

    if not args.exemplo:
        salvar_json(os.path.join(pasta_dados, "historico_v2.json"), historico)
        # Limpa links antigos de produtos que saíram do site (mais de 14 dias).
        ativos = {p["id"] for p in escolhidos}
        corte = (hoje - dt.timedelta(days=14)).isoformat()
        for chave in [k for k, v in links.items() if k.split("|")[0] not in ativos and v.get("data", "") < corte]:
            del links[chave]
        salvar_json(os.path.join(pasta_dados, "links.json"), links)
        if quer_varrer and selecionados:
            # Guarda os escolhidos (sem o link, que é recriado do cache) como base do dia.
            leves = []
            for p in selecionados:
                q = {k: v for k, v in p.items() if k != "link"}
                q["descricao"] = (q.get("descricao") or "")[:400]
                leves.append(q)
            salvar_json(os.path.join(pasta_dados, "vitrine.json"), leves)
            estado_cat["ultima_varredura"] = hoje.isoformat()
            salvar_json(os.path.join(pasta_dados, "catalogo_estado.json"), estado_cat)
        salvar_json(os.path.join(pasta_dados, "postados.json"), postados)
    print("Pronto.")


if __name__ == "__main__":
    principal()
