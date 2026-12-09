"""Gera o que a apresentação (apresentacao/index.html) usa e não vem pronto no repositório.

Uso:
    python src/apresentacao.py fontes [--pptx modelo.pptx]

fontes
    Extrai do PPTX do modelo do Canva ("Black and Yellow Modern Industrial Progress Deck") as fontes que
    ele embute, Aileron Bold (títulos) e Arimo (texto), para apresentacao/fontes/, e escreve o
    LICENCAS.md com os dados que cada fonte traz na tabela 'name'. O PPTX fica fora do git (.gitignore);
    as fontes são livres e vão para o repositório. Sem o PPTX na pasta, usa as fontes já extraídas.

Como a extração funciona
    O PowerPoint guarda cada fonte embutida em EOT (Embedded OpenType): um cabeçalho seguido da fonte.
    Quando o EOT não é comprimido (MTX) nem cifrado (XOR), o que vem depois do cabeçalho é o arquivo
    TrueType original, byte a byte.
"""
import argparse
import glob
import os
import re
import struct
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APRESENTACAO = os.path.join(RAIZ, "apresentacao")
FONTES = os.path.join(APRESENTACAO, "fontes")
MODELO_PPTX = "*Industrial Progress Deck*.pptx"

EOT_MAGICO = 0x504C              # "LP", no byte 34 do cabeçalho
EOT_COMPRIMIDO = 0x4             # TTEMBED_TTCOMPRESSED (MTX)
EOT_CIFRADO = 0x10000000         # TTEMBED_XORENCRYPTDATA
INICIO_TTF = (b"\x00\x01\x00\x00", b"OTTO", b"true")
NOMES = {0: "direitos", 8: "fabricante", 9: "designer", 11: "site do fabricante", 13: "licença", 14: "endereço da licença"}


# ------------------------------------------------------------------------------------------------ fontes
def eot_para_ttf(eot):
    """O EOT tem o tamanho total e o da fonte nos primeiros 8 bytes; a fonte fica no fim. Devolve o TTF."""
    total, tamanho_fonte, _versao, flags = struct.unpack("<IIII", eot[:16])
    if struct.unpack("<H", eot[34:36])[0] != EOT_MAGICO:
        raise ValueError("o arquivo não é um EOT")
    if flags & (EOT_COMPRIMIDO | EOT_CIFRADO):
        raise ValueError("o EOT está comprimido ou cifrado; a fonte não sai só tirando o cabeçalho")
    ttf = eot[total - tamanho_fonte:total]
    if ttf[:4] not in INICIO_TTF:
        raise ValueError("o conteúdo do EOT não é uma fonte TrueType ou OpenType")
    return ttf


def nomes_da_fonte(ttf):
    """Tabela 'name' da fonte, na plataforma Windows: {id do nome: texto}."""
    n = struct.unpack(">H", ttf[4:6])[0]
    tabelas = {ttf[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">II", ttf[20 + 16 * i:28 + 16 * i])
               for i in range(n)}
    inicio = tabelas["name"][0]
    _formato, quantos, base = struct.unpack(">HHH", ttf[inicio:inicio + 6])
    nomes = {}
    for i in range(quantos):
        plataforma, _cod, _idioma, ident, tam, desl = struct.unpack(
            ">HHHHHH", ttf[inicio + 6 + 12 * i:inicio + 18 + 12 * i])
        if plataforma == 3 and ident not in nomes:
            nomes[ident] = ttf[inicio + base + desl:inicio + base + desl + tam].decode("utf-16-be", "replace").strip()
    return nomes


def fontes_do_pptx(pptx):
    """[(nome no PowerPoint, TTF)] das fontes embutidas, na ordem do presentation.xml."""
    with zipfile.ZipFile(pptx) as z:
        pres = z.read("ppt/presentation.xml").decode("utf-8")
        rels = z.read("ppt/_rels/presentation.xml.rels").decode("utf-8")
        alvos = {}
        for rel in re.findall(r"<Relationship [^>]*>", rels):
            atributos = dict(re.findall(r'(\w+)="([^"]*)"', rel))
            alvos[atributos["Id"]] = atributos["Target"]
        return [(nome, eot_para_ttf(z.read("ppt/" + alvos[rid])))
                for nome, rid in re.findall(r'<p:font typeface="([^"]+)"[^>]*/><p:regular r:id="(rId\d+)"', pres)]


def nome_do_arquivo(nome):
    """'Aileron Bold' -> Aileron-Bold.ttf; 'Arimo' -> Arimo-Regular.ttf."""
    partes = nome.split()
    return "-".join(partes if len(partes) > 1 else partes + ["Regular"]) + ".ttf"


def licencas(feitas, pptx):
    linhas = ["# Fontes da apresentação", "",
              f"Extraídas de `{os.path.basename(pptx)}` (o modelo do Canva, fora do git) por "
              "`python src/apresentacao.py fontes`. Os dados abaixo foram lidos da tabela `name` de cada fonte.", ""]
    for arquivo, nome, nomes in feitas:
        linhas.append(f"## {nome} (`{arquivo}`)")
        linhas.append("")
        linhas.append(f"- Versão: {nomes.get(5, 'não informada')}")
        for ident, rotulo in NOMES.items():
            if ident in nomes:
                linhas.append(f"- {rotulo.capitalize()}: {nomes[ident]}")
        if 13 not in nomes:
            linhas.append("- Licença: a fonte não traz texto de licença; o aviso de direitos acima é o que ela declara.")
        linhas.append("")
    return "\n".join(linhas)


def extrair_fontes(pptx):
    if pptx is None:
        achados = sorted(glob.glob(os.path.join(RAIZ, MODELO_PPTX)))
        pptx = achados[0] if achados else None
    if pptx is None or not os.path.exists(pptx):
        existentes = sorted(glob.glob(os.path.join(FONTES, "*.ttf")))
        if existentes:
            print("PPTX do modelo não encontrado; as fontes já extraídas continuam em apresentacao/fontes/:",
                  ", ".join(os.path.basename(f) for f in existentes))
            return
        raise SystemExit(f"Não achei o PPTX do modelo ({MODELO_PPTX}) na raiz do repositório; passe --pptx.")
    os.makedirs(FONTES, exist_ok=True)
    feitas = []
    for nome, ttf in fontes_do_pptx(pptx):
        arquivo = nome_do_arquivo(nome)
        with open(os.path.join(FONTES, arquivo), "wb") as f:
            f.write(ttf)
        nomes = nomes_da_fonte(ttf)
        feitas.append((arquivo, nome, nomes))
        print(f"{arquivo:20s} {len(ttf) / 1024:6.0f} KB  {nomes.get(4, nome)}, {nomes.get(5, '')}")
    with open(os.path.join(FONTES, "LICENCAS.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(licencas(feitas, pptx))
    print("apresentacao/fontes/LICENCAS.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="etapa", required=True)
    p = sub.add_parser("fontes", help="extrai as fontes do PPTX do modelo")
    p.add_argument("--pptx", default=None, help=f"caminho do PPTX (padrão: {MODELO_PPTX} na raiz)")
    args = ap.parse_args()
    if args.etapa == "fontes":
        extrair_fontes(args.pptx)


if __name__ == "__main__":
    main()
