"""Escolhe as melhores ofertas e mantém o histórico de preços."""

import datetime as dt
import unicodedata


def _sem_acento(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def desconto_pct(produto):
    lista = produto.get("preco_lista")
    if not lista or lista <= produto["preco"]:
        return 0
    return round((lista - produto["preco"]) * 100 / lista)


# ----------------------------------------------------------------------
# Histórico de preços (guardado em data/historico.json)
def atualizar_historico(historico, produtos, hoje=None):
    hoje = hoje or dt.date.today().isoformat()
    for p in produtos:
        pontos = historico.setdefault(p["id"], [])
        if pontos and pontos[-1][0] == hoje:
            pontos[-1][1] = p["preco"]
        else:
            pontos.append([hoje, p["preco"]])
        del pontos[:-90]  # guarda no máximo 90 registros por produto
    # Remove produtos que não aparecem há mais de 60 dias.
    limite = (dt.date.fromisoformat(hoje) - dt.timedelta(days=60)).isoformat()
    for pid in [k for k, v in historico.items() if not v or v[-1][0] < limite]:
        del historico[pid]
    return historico


def resumo_historico(historico, produto):
    """Devolve (menor_preco_visto, quantidade_de_registros, e_o_menor_ate_agora)."""
    pontos = historico.get(produto["id"]) or []
    if not pontos:
        return None, 0, False
    menor = min(p[1] for p in pontos)
    return menor, len(pontos), (len(pontos) >= 3 and produto["preco"] <= menor)


# ----------------------------------------------------------------------
def neutralizar_descontos_suspeitos(produtos, desconto_maximo_pct):
    """Descontos enormes costumam vir de 'preço de lista' inflado: não os mostramos."""
    for p in produtos:
        if desconto_pct(p) > desconto_maximo_pct:
            p["preco_lista"] = None


def selecionar(produtos, cfg, hoje=None):
    """Escolhe os produtos do site.

    - Uma parte (destaques) vai pelos maiores descontos / maior comissão.
    - O resto é preenchido em rodízio entre as lojas, com uma ordem embaralhada
      que muda a cada dia, para o site ter variedade e renovar sempre.
    """
    import random

    sel = cfg["selecao"]
    minimo = sel.get("desconto_minimo_pct", 0)
    aceita_sem = sel.get("mostrar_sem_desconto", True)
    maximo = sel.get("max_produtos_no_site", 120)
    por_loja = sel.get("max_por_marca", 15)
    pct_destaque = sel.get("pct_destaques", 35)
    hoje = hoje or dt.date.today()

    proibidas = [_sem_acento(x) for x in sel.get("excluir_palavras", []) if x]

    candidatos = []
    for p in produtos:
        nome = _sem_acento(p["nome"])
        if any(x in nome for x in proibidas):
            continue
        d = desconto_pct(p)
        if d == 0 and not aceita_sem:
            continue
        if 0 < d < minimo and not aceita_sem:
            continue
        ganho = p["preco"] * (p.get("comissao_pct") or 0) / 100  # centavos por venda
        candidatos.append((d, ganho, p))

    # Destaques: maior desconto primeiro; em empate, quem rende mais comissão.
    candidatos.sort(key=lambda t: (t[0], t[1]), reverse=True)

    por_marca = {}
    escolhidos, ids = [], set()

    def pegar(p):
        n = por_marca.get(p["marca_id"], 0)
        if n >= por_loja or p["id"] in ids:
            return False
        por_marca[p["marca_id"]] = n + 1
        ids.add(p["id"])
        escolhidos.append(p)
        return True

    n_destaque = max(1, maximo * pct_destaque // 100)
    for _, _, p in candidatos:
        if len(escolhidos) >= n_destaque:
            break
        pegar(p)

    # Resto: rodízio entre lojas, embaralhado com a data como semente.
    rnd = random.Random(hoje.toordinal())
    filas = {}
    for _, _, p in candidatos:
        if p["id"] not in ids:
            filas.setdefault(p["marca_id"], []).append(p)
    for fila in filas.values():
        rnd.shuffle(fila)
    ordem_lojas = sorted(filas, key=lambda m: str(m))
    rnd.shuffle(ordem_lojas)
    while len(escolhidos) < maximo and any(filas.values()):
        for m in ordem_lojas:
            fila = filas[m]
            while fila and not pegar(fila[0]):
                fila.pop(0)
                if por_marca.get(m, 0) >= por_loja:
                    fila.clear()
            if fila:
                fila.pop(0)
                if len(escolhidos) >= maximo:
                    break

    # Na vitrine, quem tem desconto real aparece primeiro.
    escolhidos.sort(key=lambda p: desconto_pct(p), reverse=True)
    return escolhidos
