"""Dados FICTÍCIOS só para você ver como o site fica (modo --exemplo).

Nada aqui é oferta real: lojas, preços e links são inventados.
"""

import base64

_PRODUTOS = [
    ("Monitor Gamer 24 polegadas 144Hz", "Loja Exemplo Tech", 89900, 129900),
    ("Teclado Mecânico Gamer RGB", "Loja Exemplo Tech", 24900, 34900),
    ("Mouse Gamer 7200 DPI sem fio", "Loja Exemplo Tech", 11900, 15900),
    ("Headset Gamer com microfone", "Loja Exemplo Tech", 17900, 27900),
    ("Notebook 15,6 polegadas 8GB 256GB SSD", "Loja Exemplo Tech", 229900, 279900),
    ("SSD 480GB SATA", "Loja Exemplo Tech", 22900, 22900),
    ("Smart TV 43 polegadas 4K", "Casa Exemplo", 149900, 219900),
    ("Fone de ouvido Bluetooth", "Casa Exemplo", 8900, 14900),
    ("Console de videogame com 2 controles", "Games Exemplo", 299900, 349900),
    ("Cadeira Gamer reclinável", "Games Exemplo", 79900, 119900),
    ("Ar Condicionado Split 12000 BTU Inverter", "Clima Exemplo", 244800, 329900),
    ("Ar Condicionado Split 9000 BTU", "Clima Exemplo", 239800, 239800),
    ("Air Fryer 4 litros", "Casa Exemplo", 24900, 39900),
    ("Aspirador de pó robô", "Casa Exemplo", 69900, 99900),
    ("Liquidificador 900W", "Casa Exemplo", 12900, 18900),
    ("Kit 3 camisetas básicas", "Moda Exemplo", 8990, 14990),
    ("Tênis esportivo masculino", "Moda Exemplo", 14990, 24990),
    ("Perfume 100ml", "Beleza Exemplo", 18900, 27900),
    ("Kit hidratação capilar", "Beleza Exemplo", 6990, 9990),
    ("Controle sem fio para console", "Games Exemplo", 24900, 32900),
    ("Webcam Full HD", "Loja Exemplo Tech", 14900, 19900),
    ("Mousepad grande 90x40", "Games Exemplo", 5990, 5990),
    ("Roteador Wi-Fi 6", "Loja Exemplo Tech", 22900, 34900),
    ("Cafeteira elétrica 30 xícaras", "Casa Exemplo", 9990, 15990),
]

_CORES = ["#ff6a00", "#2563eb", "#16a34a", "#9333ea", "#dc2626", "#0891b2"]


def _imagem(nome, indice):
    cor = _CORES[indice % len(_CORES)]
    letra = nome[0].upper()
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'>"
        f"<rect width='400' height='300' fill='{cor}22'/>"
        f"<circle cx='200' cy='150' r='70' fill='{cor}'/>"
        f"<text x='200' y='175' font-size='72' text-anchor='middle' fill='white' "
        f"font-family='Arial,sans-serif' font-weight='bold'>{letra}</text></svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def produtos_exemplo():
    marcas = {}
    saida = []
    for i, (nome, marca, preco, lista) in enumerate(_PRODUTOS):
        marcas.setdefault(marca, f"exemplo-{len(marcas) + 1}")
        saida.append(
            {
                "id": f"exemplo-{i + 1}",
                "nome": nome,
                "descricao": "Descrição de exemplo. No modo real, vem da loja parceira.",
                "url": "#",
                "imagem": _imagem(nome, i),
                "preco": preco,
                "preco_lista": lista if lista > preco else None,
                "marca_id": marcas[marca],
                "marca_nome": marca,
                "marca_site": None,
                "categoria": "",
                "comissao_pct": 2.8,
                "atualizado_em": None,
                "link": "#",
            }
        )
    return saida
