"""Gera o PDF do relatório a partir do relatorio/relatorio.html, com o Chrome ou o Edge em modo headless.

Uso:
    python relatorio/gerar_pdf.py [saida.pdf]      (padrão: output/relatorio/relatorio.pdf)

O PDF fica em output/, que não vai para o repositório: ele sai do HTML e das figuras, que estão
versionados, e é gerado de novo a cada mudança.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NAVEGADORES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser"),
    shutil.which("msedge"),
]


def main():
    saida = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parent / "output" / "relatorio" / "relatorio.pdf"
    saida = saida.resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    navegador = next((n for n in NAVEGADORES if n and Path(n).exists()), None)
    if navegador is None:
        raise SystemExit("Não achei o Chrome nem o Edge para imprimir o PDF.")
    with tempfile.TemporaryDirectory() as perfil:   # perfil próprio: não interfere no navegador aberto
        subprocess.run([navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={perfil}", f"--print-to-pdf={saida}",
                        (AQUI / "relatorio.html").as_uri()],
                       check=True, timeout=180, capture_output=True)
    paginas = len(re.findall(rb"/Type\s*/Page[^s]", saida.read_bytes()))
    print(f"{saida} ({paginas} páginas)")


if __name__ == "__main__":
    main()
