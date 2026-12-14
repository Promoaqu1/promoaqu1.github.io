"""Teste local: sobe uma 'Lomadee de mentira' e roda o robô inteiro contra ela.

Serve para conferir que o robô lê a resposta no formato da documentação oficial.
Não usa a internet nem a sua chave. Uso:  python tests/teste_api_simulada.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAVE = "lmd_test_chave_falsa"

MARCAS = [
    {"id": "m1", "name": "Loja Alfa", "site": "https://alfa.example", "segment": "Eletrônicos",
     "commission": {"value": 2.8, "transfer": "cpa"}, "channels": []},
    {"id": "m2", "name": "Loja Beta", "site": "https://beta.example", "segment": "Casa",
     "commission": {"value": 4, "transfer": "cpa"}, "channels": []},
    {"id": "m3", "name": "Loja Bloqueada", "site": "https://bloq.example", "segment": "Moda",
     "commission": {"value": 5, "transfer": "cpa"}, "channels": []},
]


def produto(i, marca, nome, preco, lista, disponivel=True):
    return {
        "organizationId": marca, "id": f"p{i}", "available": disponivel, "name": nome,
        "description": "<p>Descrição <b>em HTML</b></p>", "url": f"https://{marca}.example/p{i}",
        "images": [{"url": f"https://img.example/{i}.jpg"}],
        "options": [{"id": f"o{i}", "name": "padrão", "available": disponivel,
                     "pricing": [{"price": preco / 100, "listPrice": lista / 100}], "images": []}],
    }


PRODUTOS = [
    produto(1, "m1", "Monitor Gamer 24 polegadas", 89900, 129900),
    produto(2, "m1", "Teclado Mecânico", 24900, 24900),
    produto(3, "m2", "Air Fryer 4L", 24900, 39900),
    produto(4, "m3", "Camiseta (marca sem link liberado)", 5000, 9000),
    produto(5, "m2", "Produto indisponível", 1000, 2000, disponivel=False),
    produto(6, "m1", "Produto com desconto absurdo", 1000, 90000),
    produto(7, "m1", "Pelúcia Mickey Mouse", 9900, 22900),
]
LINKS_CRIADOS = []


class Falsa(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, status, obj):
        corpo = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _autorizado(self):
        if self.headers.get("x-api-key") != CHAVE:
            self._json(401, {"success": False, "message": "chave inválida", "code": "unauthorized"})
            return False
        return True

    def do_GET(self):
        if not self._autorizado():
            return
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path == "/affiliate/brands":
            self._json(200, {"data": MARCAS, "pagination": {"total": 3, "page": 1, "limit": 20, "totalPages": 1}})
        elif url.path == "/affiliate/products":
            termo = (q.get("search") or [""])[0].lower()
            dados = [p for p in PRODUTOS if not termo or any(t in p["name"].lower() for t in termo.split())]
            self._json(200, {"data": dados})
        else:
            self._json(404, {"message": "não existe"})

    def do_POST(self):
        if not self._autorizado():
            return
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode())
        if self.path != "/affiliate/shortener/url":
            return self._json(404, {})
        if corpo["organizationId"] == "m3":
            return self._json(200, [{"id": "c1", "name": "Meu canal", "shortUrls": [],
                                     "message": "Marca exige aprovação"}])
        sufixo = corpo["url"].rsplit("/", 1)[-1]
        LINKS_CRIADOS.append(corpo)
        self._json(200, [{"id": "c1", "name": "Meu canal", "availableChannel": {"id": "x", "name": "x"},
                          "shortUrls": [f"https://lmdee.test/{sufixo}-{corpo.get('mdasc', 'x')}"]}])


def main():
    servidor = HTTPServer(("127.0.0.1", 0), Falsa)
    porta = servidor.server_address[1]
    threading.Thread(target=servidor.serve_forever, daemon=True).start()

    tmp = tempfile.mkdtemp()
    projeto = os.path.join(tmp, "projeto")
    shutil.copytree(RAIZ, projeto, ignore=shutil.ignore_patterns("data", "docs", "__pycache__", ".git"))
    os.makedirs(os.path.join(projeto, "data"))
    cfg_path = os.path.join(projeto, "config.json")
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    cfg["lomadee"]["termos_de_busca"] = ["monitor", "air fryer", "camiseta", "teclado", "absurdo", "indisponível", "mouse"]
    cfg["telegram"]["desconto_minimo_pct"] = 15
    json.dump(cfg, open(cfg_path, "w", encoding="utf-8"), ensure_ascii=False)

    env = dict(os.environ, LOMADEE_API_KEY=CHAVE, LOMADEE_BASE_URL=f"http://127.0.0.1:{porta}",
               LOMADEE_SEM_PAUSA="1")
    env.pop("TELEGRAM_BOT_TOKEN", None)
    saida = os.path.join(tmp, "site")
    r = subprocess.run([sys.executable, "-m", "robo.run", "--simular-telegram", "--saida", saida],
                       cwd=projeto, env=env, capture_output=True, text=True)
    print(r.stdout)
    print(r.stderr)
    erros = []

    def confere(cond, msg):
        print(("OK   " if cond else "FALHA"), msg)
        if not cond:
            erros.append(msg)

    confere(r.returncode == 0, "o robô terminou sem erro")
    indice = open(os.path.join(saida, "index.html"), encoding="utf-8").read() if os.path.exists(os.path.join(saida, "index.html")) else ""
    confere("Monitor Gamer 24 polegadas" in indice, "o monitor aparece no site")
    confere("Air Fryer 4L" in indice, "a air fryer aparece no site")
    confere("Mickey" not in indice, "produto de palavra excluída (Mickey) ficou de fora")
    confere("Produto indisponível" not in indice, "produto indisponível ficou de fora")
    confere("sem link liberado" not in indice, "produto sem link de afiliado ficou de fora")
    confere("https://lmdee.test/p1-site" in indice, "o link de afiliado (mdasc=site) está no botão")
    confere("https://alfa.example" not in indice, "o link direto da loja NÃO aparece (só o de afiliado)")
    confere("-98%" not in indice and "-99%" not in indice, "desconto absurdo foi neutralizado")
    confere("-31%" in indice and "-38%" in indice, "descontos calculados (-31% e -38%)")
    confere("R$ 899,00" in indice and "R$ 1.299,00" in indice, "preços formatados em reais")
    confere("Telegram: " in r.stdout and "mensagem de Telegram" in r.stdout, "simulou mensagens de Telegram")
    confere("p1-telegram" in r.stdout or "p3-telegram" in r.stdout, "o Telegram usa link com mdasc=telegram")
    confere(os.path.exists(os.path.join(projeto, "data", "links.json")), "guardou o cache de links")
    n_antes = len(LINKS_CRIADOS)

    # Segunda rodada: os links devem vir do cache (nenhum link novo para o site).
    r2 = subprocess.run([sys.executable, "-m", "robo.run", "--sem-telegram", "--saida", saida],
                        cwd=projeto, env=env, capture_output=True, text=True)
    confere(r2.returncode == 0, "segunda rodada terminou sem erro")
    confere(len(LINKS_CRIADOS) == n_antes, "segunda rodada reaproveitou os links do cache")

    # Chave errada: deve falhar sem mexer no site.
    antes = os.path.getmtime(os.path.join(saida, "index.html"))
    env_ruim = dict(env, LOMADEE_API_KEY="chave_errada")
    r3 = subprocess.run([sys.executable, "-m", "robo.run", "--sem-telegram", "--saida", saida],
                        cwd=projeto, env=env_ruim, capture_output=True, text=True)
    confere(r3.returncode != 0 and "recusou a chave" in (r3.stdout + r3.stderr), "chave errada dá erro claro")
    confere(os.path.getmtime(os.path.join(saida, "index.html")) == antes, "chave errada não altera o site")

    servidor.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
    if erros:
        print(f"\n{len(erros)} verificação(ões) falharam.")
        sys.exit(1)
    print("\nTodas as verificações passaram.")


if __name__ == "__main__":
    main()
