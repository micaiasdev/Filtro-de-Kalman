"""Abre a apresentação: sobe um servidor local na raiz do repositório e abre a página no navegador.

    python apresentacao/abrir.py                       # porta 8000, ou a próxima livre
    python apresentacao/abrir.py --porta 8765 --sem-navegador
    python apresentacao/abrir.py --pdf                 # PDF de reserva em output/apresentacao/

Precisa de servidor porque, aberta direto como arquivo (file://), a página fica sem as fontes locais e
sem os módulos JavaScript: o Chrome bloqueia os dois. A raiz é a do repositório, e não a pasta
apresentacao/, porque a página usa figuras de relatorio/figuras/.

Com --pdf, imprime o PDF de reserva (o ?print-pdf do reveal.js, um slide por página, com os três painéis do
slide 12 juntos) com o Chrome ou o Edge em modo headless, e sai. Os vídeos saem parados num quadro; o do slide 11,
no fim da jogada, com o gráfico completo e as contagens finais. O PDF fica em output/, que não vai para o
repositório.
"""
import argparse
import functools
import http.server
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import webbrowser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(RAIZ, "output", "apresentacao", "apresentacao.pdf")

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


def imprimir_pdf(url, saida):
    """O ?print-pdf do reveal.js impresso pelo Chrome ou pelo Edge sem janela, com o mesmo navegador que imprime o
    relatório. O tempo virtual deixa a página baixar os vídeos e montar os gráficos antes da impressão."""
    sys.path.insert(0, os.path.join(RAIZ, "relatorio"))
    from gerar_pdf import NAVEGADORES
    navegador = next((n for n in NAVEGADORES if n and os.path.exists(n)), None)
    if navegador is None:
        raise SystemExit("Não achei o Chrome nem o Edge para imprimir o PDF.")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    with tempfile.TemporaryDirectory() as perfil:       # perfil próprio: não interfere no navegador aberto
        subprocess.run([navegador, "--headless=new", "--no-pdf-header-footer", f"--user-data-dir={perfil}",
                        "--virtual-time-budget=30000", f"--print-to-pdf={saida}", url + "?print-pdf"],
                       check=True, timeout=300, capture_output=True)
    with open(saida, "rb") as f:
        paginas = len(re.findall(rb"/Type\s*/Page[^s]", f.read()))
    print(f"{saida} ({paginas} páginas)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--porta", type=int, default=8000, help="primeira porta a tentar (padrão: 8000)")
    ap.add_argument("--sem-navegador", action="store_true", help="só sobe o servidor")
    ap.add_argument("--pdf", nargs="?", const=PDF, metavar="SAIDA",
                    help=f"imprime o PDF de reserva e sai (padrão: {os.path.relpath(PDF, RAIZ)})")
    args = ap.parse_args()

    porta = porta_livre(args.porta)
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", porta), functools.partial(Pagina, directory=RAIZ))
    url = f"http://127.0.0.1:{porta}/apresentacao/"
    if args.pdf:
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        try:
            imprimir_pdf(url, os.path.abspath(args.pdf))
        finally:
            servidor.shutdown()
        return
    print(f"Apresentação em {url} (Ctrl+C para parar)", flush=True)
    if not args.sem_navegador:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
