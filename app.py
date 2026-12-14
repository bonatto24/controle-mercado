"""Controle de Mercado - sistema local. Execute: python app.py  (ou dê dois cliques em iniciar.bat)."""
import json
import os
import re
import sys
import threading
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import banco

PORTA = int(os.environ.get("MERCADO_PORTA", "8765"))
ESTATICOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
ROTAS = [
    ("GET", r"/api/estado", lambda d: banco.estado()),
    ("POST", r"/api/identificar", lambda d: banco.identificar(d.get("nome"))),
    ("POST", r"/api/compras", lambda d: banco.nova_compra(d)),
    ("PUT", r"/api/compras/(\d+)", lambda d, i: banco.editar_compra(i, d)),
    ("DELETE", r"/api/compras/(\d+)", lambda d, i: banco.excluir_compra(i)),
    ("POST", r"/api/produtos", lambda d: banco.novo_produto(d)),
    ("POST", r"/api/produtos/unificar", lambda d: banco.unificar(d)),
    ("POST", r"/api/produtos/separar", lambda d: banco.separar(d)),
    ("PUT", r"/api/produtos/(\d+)", lambda d, i: banco.editar_produto(i, d)),
    ("DELETE", r"/api/produtos/(\d+)", lambda d, i: banco.excluir_produto(i)),
    ("POST", r"/api/ignorar", lambda d: banco.ignorar(d)),
    ("PUT", r"/api/lista/(\d+)", lambda d, i: banco.gravar_lista(i, d)),
    ("POST", r"/api/lista/limpar", lambda d: banco.limpar_ajustes_lista()),
    ("PUT", r"/api/orcamento", lambda d: banco.gravar_orcamento(d)),
]


class Pedido(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _enviar(self, status, corpo, tipo="application/json; charset=utf-8", extra=None):
        if not isinstance(corpo, bytes):
            corpo = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def _tratar(self):
        porta = self.server.server_address[1]
        # só aceita acesso feito pelo próprio computador
        if self.headers.get("Host") not in (f"127.0.0.1:{porta}", f"localhost:{porta}"):
            return self._enviar(403, {"erro": "Acesso negado."})
        caminho = self.path.split("?")[0]
        metodo = self.command
        try:
            if metodo == "GET" and caminho in ESTATICOS:
                arquivo, tipo = ESTATICOS[caminho]
                with open(os.path.join(banco.BASE, "static", arquivo), "rb") as f:
                    return self._enviar(200, f.read(), tipo)
            if metodo == "GET" and caminho == "/api/ping":
                return self._enviar(200, {"app": "controle-mercado", "pasta": banco.PASTA_DADOS})
            if metodo == "GET" and caminho == "/api/exportar.csv":
                return self._enviar(200, banco.exportar_csv(), "text/csv; charset=utf-8",
                                    {"Content-Disposition": 'attachment; filename="compras.csv"'})
            dados = {}
            if metodo != "GET":
                if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                    return self._enviar(415, {"erro": "Formato inválido."})
                tamanho = int(self.headers.get("Content-Length") or 0)
                if tamanho > 100_000:
                    return self._enviar(413, {"erro": "Pedido grande demais."})
                dados = json.loads(self.rfile.read(tamanho) or b"{}")
                if not isinstance(dados, dict):
                    raise banco.Erro("Formato inválido.")
            for m, padrao, funcao in ROTAS:
                achado = re.fullmatch(padrao, caminho)
                if m == metodo and achado:
                    resposta = funcao(dados, *map(int, achado.groups()))
                    return self._enviar(200, {} if resposta is None else resposta)
            self._enviar(404, {"erro": "Não encontrado."})
        except banco.Erro as e:
            self._enviar(400, {"erro": str(e)})
        except Exception as e:  # mostra o problema na tela em vez de travar
            print("ERRO:", repr(e), file=sys.stderr)
            self._enviar(500, {"erro": f"Erro interno: {e}"})

    do_GET = do_POST = do_PUT = do_DELETE = _tratar


class Servidor(ThreadingHTTPServer):
    # no Windows, reutilizar o endereço permitiria dois servidores na mesma porta
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def ja_aberto(porta):
    try:
        sem_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with sem_proxy.open(f"http://127.0.0.1:{porta}/api/ping", timeout=1) as r:
            d = json.load(r)
        return d.get("app") == "controle-mercado" and d.get("pasta") == banco.PASTA_DADOS
    except Exception:
        return False


def abrir_navegador(endereco):
    if not os.environ.get("MERCADO_SEM_NAVEGADOR"):
        webbrowser.open(endereco)


def main():
    for porta in range(PORTA, PORTA + 10):
        if ja_aberto(porta):
            print("O sistema já está aberto. Abrindo no navegador...")
            abrir_navegador(f"http://127.0.0.1:{porta}")
            return
    banco.preparar()
    for porta in range(PORTA, PORTA + 10):
        try:
            servidor = Servidor(("127.0.0.1", porta), Pedido)
            break
        except OSError:
            continue
    else:
        sys.exit("Nenhuma porta livre entre %d e %d." % (PORTA, PORTA + 9))
    endereco = f"http://127.0.0.1:{porta}"
    print("Controle de Mercado rodando em", endereco)
    print("Seus dados ficam em:", banco.ARQUIVO)
    print("Para encerrar, feche esta janela (ou Ctrl+C).", flush=True)
    threading.Timer(0.5, abrir_navegador, args=[endereco]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    if sys.version_info < (3, 8):
        sys.exit("É preciso Python 3.8 ou mais novo.")
    main()
