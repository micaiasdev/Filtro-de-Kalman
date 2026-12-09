"""Abre a apresentação: sobe um servidor local na raiz do repositório e abre a página no navegador.

    python apresentacao/abrir.py                       # porta 8000, ou a próxima livre
    python apresentacao/abrir.py --porta 8765 --sem-navegador

Precisa de servidor porque, aberta direto como arquivo (file://), a página fica sem as fontes locais e
sem os módulos JavaScript: o Chrome bloqueia os dois. A raiz é a do repositório, e não a pasta
apresentacao/, porque a página usa figuras de relatorio/figuras/.
"""
import argparse
import functools
import http.server
import os
import socket
import webbrowser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# No Windows, o mimetypes lê o registro, que às vezes diz text/plain para .js; aí o navegador recusa
# os módulos. Os tipos daqui valem antes dos do sistema.
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".mp4": "video/mp4",
         ".ttf": "font/ttf", ".md": "text/markdown; charset=utf-8"}


class Pagina(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **TIPOS}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")      # editou e recarregou: nada de cópia velha
        super().end_headers()

    def log_message(self, *args):
        pass


def porta_livre(inicio):
    for porta in range(inicio, inicio + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", porta)) != 0:
                return porta
    raise SystemExit(f"Nenhuma porta livre entre {inicio} e {inicio + 49}.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--porta", type=int, default=8000, help="primeira porta a tentar (padrão: 8000)")
    ap.add_argument("--sem-navegador", action="store_true", help="só sobe o servidor")
    args = ap.parse_args()

    porta = porta_livre(args.porta)
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", porta), functools.partial(Pagina, directory=RAIZ))
    url = f"http://127.0.0.1:{porta}/apresentacao/"
    print(f"Apresentação em {url} (Ctrl+C para parar)", flush=True)
    if not args.sem_navegador:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
