"""Posta ofertas novas no canal do Telegram."""

import datetime as dt
import html
import json
import urllib.error
import urllib.parse
import urllib.request

from .selecao import desconto_pct
from .site import dinheiro


def _chamar(token, metodo, dados, base="https://api.telegram.org"):
    url = f"{base}/bot{token}/{metodo}"
    corpo = urllib.parse.urlencode(dados).encode()
    req = urllib.request.Request(url, data=corpo, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as err:
        try:
            return json.loads(err.read().decode())
        except Exception:
            return {"ok": False, "description": f"HTTP {err.code}"}
    except (urllib.error.URLError, TimeoutError) as err:
        return {"ok": False, "description": str(err)}


def montar_legenda(p, link, aviso):
    d = desconto_pct(p)
    linhas = [f"🔥 <b>{html.escape(p['nome'][:160])}</b>", ""]
    if p.get("preco_lista"):
        linhas.append(f"De <s>{dinheiro(p['preco_lista'])}</s> por <b>{dinheiro(p['preco'])}</b> (-{d}%)")
    else:
        linhas.append(f"Por <b>{dinheiro(p['preco'])}</b>")
    linhas += [f"🏬 {html.escape(p['marca_nome'])}", "", f"👉 {html.escape(link)}", "",
               f"<i>{html.escape(aviso)} Preço e estoque podem mudar.</i>"]
    return "\n".join(linhas)[:1000]


def escolher_para_postar(produtos, postados, cfg_tg, hoje=None):
    hoje = hoje or dt.date.today()
    minimo = cfg_tg.get("desconto_minimo_pct", 15)
    repetir = cfg_tg.get("repetir_apos_dias", 7)
    candidatos = []
    for p in produtos:
        d = desconto_pct(p)
        if d < minimo:
            continue
        antes = postados.get(p["id"])
        if antes:
            dias = (hoje - dt.date.fromisoformat(antes["data"])).days
            caiu = p["preco"] <= antes["preco"] * 0.9
            if dias < repetir and not caiu:
                continue
        candidatos.append((d, p))
    candidatos.sort(key=lambda t: t[0], reverse=True)
    return [p for _, p in candidatos[: cfg_tg.get("max_posts_por_execucao", 5)]]


def postar(token, chat_id, p, link, aviso, simular=False):
    legenda = montar_legenda(p, link, aviso)
    if simular:
        print("--- (simulação) mensagem de Telegram ---")
        print(legenda)
        print()
        return True
    imagem = p.get("imagem")
    if imagem and imagem.startswith("http"):
        r = _chamar(token, "sendPhoto", {"chat_id": chat_id, "photo": imagem, "caption": legenda, "parse_mode": "HTML"})
        if r.get("ok"):
            return True
    r = _chamar(token, "sendMessage", {"chat_id": chat_id, "text": legenda, "parse_mode": "HTML", "disable_web_page_preview": "false"})
    if not r.get("ok"):
        print(f"  Telegram recusou a mensagem: {r.get('description')}")
    return bool(r.get("ok"))
