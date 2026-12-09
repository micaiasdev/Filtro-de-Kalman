"""Gera o que a apresentação (apresentacao/index.html) usa e não vem pronto no repositório.

Uso (da raiz do repositório):
    python src/apresentacao.py fontes [--pptx modelo.pptx]
    python src/apresentacao.py figuras

fontes
    Extrai do PPTX do modelo do Canva ("Black and Yellow Modern Industrial Progress Deck") as fontes que
    ele embute, Aileron Bold (títulos) e Arimo (texto), para apresentacao/fontes/, e escreve o
    LICENCAS.md com os dados que cada fonte traz na tabela 'name'. O PPTX fica fora do git (.gitignore);
    as fontes são livres e vão para o repositório. Sem o PPTX na pasta, usa as fontes já extraídas.

figuras
    Para apresentacao/imagens/: uma miniatura de cada vídeo (V01 a V04), com um anel âmbar em volta da bola,
    e a Figura 2 do relatório (passos do detector) com texto claro e fundo transparente, para o fundo escuro
    dos slides. Lê os vídeos de files/ e o cache da varredura do experimento de detecção
    (python src/experimentos.py deteccao); sem o cache, refaz a varredura, que lê o V04 take2 inteiro.

videos
    Recorta os trechos das demonstrações (TRECHOS) para apresentacao/videos/, em H.264 a 960 × 540: o
    navegador não toca o HEVC dos MOV de forma confiável. Cada MOV é lido em sequência desde o quadro 0, como
    no track.py, para o quadro k do recorte ser o mesmo quadro k do rastreador. Os vídeos ficam fora do git.

dados
    Para apresentacao/dados/: em cada trecho, os candidatos do detector quadro a quadro (o mesmo cache dos
    experimentos), a anotação e os anteparos da Tabela 4; a gravidade e o coeficiente do quique medidos no
    V02, para a simulação; e as tabelas do relatório e os CSV dos experimentos, para os gráficos.

Sem etapa, faz todas, na ordem.

Como a extração funciona
    O PowerPoint guarda cada fonte embutida em EOT (Embedded OpenType): um cabeçalho seguido da fonte.
    Quando o EOT não é comprimido (MTX) nem cifrado (XOR), o que vem depois do cabeçalho é o arquivo
    TrueType original, byte a byte.
"""
import argparse
import csv
import glob
import html.parser
import json
import os
import re
import struct
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APRESENTACAO = os.path.join(RAIZ, "apresentacao")
FONTES = os.path.join(APRESENTACAO, "fontes")
IMAGENS = os.path.join(APRESENTACAO, "imagens")
MODELO_PPTX = "*Industrial Progress Deck*.pptx"

V01 = os.path.join("files", "V01_calibracao_take1_60fps.MOV")
# Miniaturas do slide 3: (arquivo, vídeo, quadro). Os quadros dos V02 a V04 têm anotação, que dá o centro do
# anel; no V01, a bola parada é o único candidato do detector. O V04 q11240 é o da Figura 2.
MINIATURAS = (("v01.jpg", "V01", 300), ("v02.jpg", "V02", 416), ("v03.jpg", "V03", 240), ("v04.jpg", "V04", 11240))
TAMANHO_MINIATURA = (640, 360)
AMBAR_BGR = (33, 166, 255)          # #ffa621, o âmbar do modelo

VIDEOS = os.path.join("apresentacao", "videos")     # relativo à raiz: o VideoWriter não aceita o "ã" do caminho
DADOS = os.path.join(APRESENTACAO, "dados")
# Trechos das demonstrações: o vídeo vai de q0 a q1 (inclusive); os candidatos, de pre a q1, para o filtro chegar
# ao q0 com a trilha já formada. V03 e V02 começam no quadro 0, como as rodadas com anteparo da Tabela 4.
TRECHOS = {
    "v04_jogada": ("V04", 11117, 11318, 10997),   # a jogada escolhida pela Pessoa B (anotacoes/trechos_entrega.csv)
    "v03_rolando": ("V03", 190, 340, 0),          # a bola rolando, com as oclusões de 10 a 45 quadros
    "v02_quiques": ("V02", 380, 460, 0),          # o quique do q400, o voo inteiro (403–431) e o quique seguinte
}
V02_ANTES_DO_QUIQUE = (382, 399)                    # a bola caindo até o quique do q400 (V02_QUIQUE é o q401)
TABELAS_RELATORIO = os.path.join("relatorio", "relatorio.html")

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


# ------------------------------------------------------------------------------------------------ figuras
def quadro_reduzido(video, k):
    """O quadro k do vídeo, lido em sequência desde o 0 e reduzido para a largura de trabalho, como no track.py
    (pular direto para o quadro k num MOV HEVC pode cair num quadro vizinho)."""
    import cv2
    from experimentos import WIDTH
    cap = cv2.VideoCapture(video)
    w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    for _ in range(k + 1):
        ok, fr = cap.read()
        if not ok:
            raise SystemExit(f"{video} acaba antes do quadro {k}")
    cap.release()
    return cv2.resize(fr, (WIDTH, int(round(h0 * WIDTH / w0))), interpolation=cv2.INTER_AREA)


def gerar_figuras():
    import cv2
    import experimentos as ex
    from detector import ColorBallDetector

    os.makedirs(IMAGENS, exist_ok=True)
    video, path = ex.ANOT["V04"]                            # o mesmo começo do exp_deteccao
    fora = ex.ANOT_ERRADA.get("V04", set()) | ex.ANOT_AMBIGUA.get("V04", set())
    ann = {k: a for k, a in ex.load_anot(path, ex.video_width(video)).items() if k not in fora}
    vis = {k: (x, y) for k, (v, x, y, _) in ann.items() if v}
    res = ex.varredura_deteccao(video, vis, os.path.join(ex.OUT, "deteccao", "varredura.pkl"), refazer=False)
    det = ColorBallDetector()
    det.static = res["static"]
    ex.fig_passos(res["quadros"], vis, det, os.path.join(IMAGENS, "deteccao_passos.png"),
                  tinta="#ffffff", tinta2="#bbbbbb", fundo="none")
    print("apresentacao/imagens/deteccao_passos.png")

    for arquivo, nome, k in MINIATURAS:
        if nome == "V04":
            img = res["quadros"][k].copy()                  # já lido em sequência pela varredura
        else:
            img = quadro_reduzido(V01 if nome == "V01" else ex.ANOT[nome][0], k)
        if nome == "V01":
            cands = ColorBallDetector().detect(img)[0]
            if len(cands) != 1:
                raise SystemExit(f"V01 q{k}: esperava só a bola parada, achei {len(cands)} candidatos")
            x, y = cands[0].x, cands[0].y
        else:
            video, path = ex.ANOT[nome]
            vis_k, x, y, _ = ex.load_anot(path, ex.video_width(video))[k]
            if not vis_k:
                raise SystemExit(f"{nome} q{k}: a bola não está visível na anotação")
        cv2.circle(img, (int(round(x)), int(round(y))), 17, AMBAR_BGR, 3, cv2.LINE_AA)
        img = cv2.resize(img, TAMANHO_MINIATURA, interpolation=cv2.INTER_AREA)
        ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        with open(os.path.join(IMAGENS, arquivo), "wb") as f:     # o cv2.imwrite falha calado com o "ã" do caminho
            f.write(jpg.tobytes())
        print(f"apresentacao/imagens/{arquivo}  ({nome} q{k}, bola em {x:.0f}, {y:.0f})")


# ------------------------------------------------------------------------------------------------ vídeos
def video_do_trecho(nome):
    import experimentos as ex
    return ex.ANOT[TRECHOS[nome][0]][0]


def gerar_videos():
    """Grava cada trecho em H.264 pelo Media Foundation do Windows (o OpenCV daqui não tem o x264), com o fps do
    MOV, e confere que o MP4 tem um quadro para cada quadro do trecho."""
    import cv2
    import experimentos as ex
    os.makedirs(VIDEOS, exist_ok=True)
    for nome, (_, q0, q1, _) in TRECHOS.items():
        video = video_do_trecho(nome)
        fps = ex.video_fps(video)
        cap = cv2.VideoCapture(video)
        w0, h0 = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        size = (ex.WIDTH, int(round(h0 * ex.WIDTH / w0)))
        saida = os.path.join(VIDEOS, f"{nome}.mp4")
        escritor = cv2.VideoWriter(saida, cv2.CAP_MSMF, cv2.VideoWriter_fourcc(*"H264"), fps, size)
        if not escritor.isOpened():
            raise SystemExit("O Media Foundation não abriu o codificador H.264 (só existe no Windows).")
        for _ in range(q0):                              # grab: avança sem converter o quadro
            if not cap.grab():
                raise SystemExit(f"{video} acaba antes do quadro {q0}")
        for k in range(q0, q1 + 1):
            ok, fr = cap.read()
            if not ok:
                raise SystemExit(f"{video} acaba antes do quadro {q1}")
            escritor.write(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
        cap.release()
        escritor.release()
        lidos, cap = 0, cv2.VideoCapture(saida)
        while cap.grab():
            lidos += 1
        cap.release()
        if lidos != q1 - q0 + 1:
            raise SystemExit(f"{saida}: {lidos} quadros, esperava {q1 - q0 + 1}")
        print(f"{saida}  q{q0}–{q1}, {lidos} quadros a {fps:.3f} fps, {os.path.getsize(saida) / 1e6:.1f} MB")


# ------------------------------------------------------------------------------------------------ dados
def escrever_json(nome, dados):
    os.makedirs(DADOS, exist_ok=True)
    caminho = os.path.join(DADOS, nome)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))     # floats com todos os dígitos
    print(f"apresentacao/dados/{nome}  ({os.path.getsize(caminho) / 1024:.0f} KB)")


def anotacao_valida(nome_video):
    """Anotação do vídeo (V02, V03 ou V04) a 960 px, sem os quadros errados ou ambíguos que as métricas excluem."""
    import experimentos as ex
    video, path = ex.ANOT[nome_video]
    fora = ex.ANOT_ERRADA.get(nome_video, set()) | ex.ANOT_AMBIGUA.get(nome_video, set())
    return {k: a for k, a in ex.load_anot(path, ex.video_width(video)).items() if k not in fora}


def numero(texto):
    """'2,4' -> 2.4; '−0,1' -> -0.1; o resto fica texto."""
    t = texto.strip().replace("−", "-").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return texto


def anteparos_da_tabela4(nome_video):
    """As rodadas com anteparo do experimento (iii) neste vídeo (tabela_oclusao.csv, CV 800): o retângulo em
    960 px, os quadros escondidos e o desfecho, para a demonstração começar dos mesmos casos."""
    import cv2
    import experimentos as ex
    from track import scale_rect
    caminho = os.path.join(ex.OUT, "oclusao", "tabela_oclusao.csv")
    cap = cv2.VideoCapture(ex.ANOT[nome_video][0])
    src = (cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    casos = []
    with open(caminho, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not r["caso"].startswith(nome_video.lower() + "_"):
                continue
            rect = scale_rect([float(v) for v in r["anteparo"].split(",")], src, (ex.WIDTH, ex.WIDTH * 9 // 16))
            casos.append({"caso": r["caso"], "escondidos": int(r["escondidos"]), "q0": int(r["q0"]),
                          "q1": int(r["q1"]), "max_dark": int(r["max_dark"]), "desfecho": r["desfecho"],
                          "erro_medio": numero(r["erro_medio"]), "erro_max": numero(r["erro_max"]),
                          "anteparo": list(rect)})
    return casos


def dados_trecho(nome):
    import experimentos as ex
    nome_video, q0, q1, pre = TRECHOS[nome]
    video = ex.ANOT[nome_video][0]
    dets = ex.detections(video, os.path.join(ex.OUT, "anotacao", f"det_{nome_video}.pkl"), refazer=False)
    ann = anotacao_valida(nome_video)
    janela = range(pre, q1 + 1)
    return {
        "nome": nome, "video": f"videos/{nome}.mp4", "fonte": os.path.basename(video),
        "fps": ex.video_fps(video), "largura": ex.WIDTH, "altura": ex.WIDTH * 9 // 16,
        "q0": q0, "q1": q1, "pre": pre,
        # candidatos (x, y, área) de pre a q1, na ordem do detector
        "cands": [[[float(v) for v in c] for c in dets[k]] for k in janela],
        "anot": [[k, ann[k][1], ann[k][2]] for k in janela if k in ann and ann[k][0]],
        "invisivel": [k for k in janela if k in ann and not ann[k][0]],
        "eventos": [[k, ann[k][3]] for k in janela if k in ann and ann[k][3]],
        "anteparos": anteparos_da_tabela4(nome_video) if nome_video in ("V02", "V03") else [],
    }


def parabola(ann, ks, fps):
    """Ajuste de x(t) (reta) e y(t) (parábola) aos quadros ks visíveis da anotação; t em s a partir de ks[0]."""
    import numpy as np
    ks = [k for k in ks if k in ann and ann[k][0]]
    t = (np.array(ks) - ks[0]) / fps
    return ks[0], np.polyfit(t, [ann[k][1] for k in ks], 1), np.polyfit(t, [ann[k][2] for k in ks], 2), len(ks)


def dados_simulacao():
    """A gravidade na imagem, a mediana dos voos do V02 (o mesmo cálculo do relatório: uma parábola por voo,
    nos pontos do detector junto à anotação), e o coeficiente do quique do q400: a razão entre as velocidades
    verticais logo depois e logo antes, no instante em que as parábolas da queda e do voo q403–431 se cruzam."""
    import numpy as np
    import experimentos as ex
    ann = anotacao_valida("V02")
    dets = ex.detections(ex.V02, os.path.join(ex.OUT, "anotacao", "det_V02.pkl"), refazer=False)
    g_voos = [float(np.hypot(2 * cx[0], 2 * cy[0])) for _, _, cx, cy in ex.voos(ann, dets)]
    k_voo, cx, cy, n_voo = parabola(ann, range(*ex.V02_VOO), ex.FPS)
    k_queda, _, cy0, n_queda = parabola(ann, range(V02_ANTES_DO_QUIQUE[0], V02_ANTES_DO_QUIQUE[1] + 1), ex.FPS)
    # as duas parábolas em quadros absolutos: y(q) com t = (q − k)/60
    em_q = lambda c, k: np.poly1d(c)(np.poly1d([1 / ex.FPS, -k / ex.FPS]))
    yq_voo, yq_queda = em_q(cy, k_voo), em_q(cy0, k_queda)
    raizes = [r.real for r in (yq_voo - yq_queda).roots if abs(r.imag) < 1e-9 and 396 <= r.real <= 406]
    if len(raizes) != 1:
        raise SystemExit(f"Não achei um único cruzamento das parábolas perto do quique: {raizes}")
    q_quique = raizes[0]
    v_antes = np.polyder(yq_queda)(q_quique) * ex.FPS     # px/quadro -> px/s
    v_depois = np.polyder(yq_voo)(q_quique) * ex.FPS
    return {
        "gravidade": float(np.median(g_voos)), "gravidade_voos": g_voos,
        "vx_voo": cx[0], "vy_voo": np.polyder(yq_voo)(k_voo) * ex.FPS, "quadros_voo": n_voo, "quadros_queda": n_queda,
        "quique_q": q_quique, "vy_antes": v_antes, "vy_depois": v_depois, "restituicao": -v_depois / v_antes,
        "fps": ex.FPS,
        "fonte": "V02: gravidade, mediana dos voos (como no relatório); quique do q400, anotação de q382–431",
    }


class _Tabelas(html.parser.HTMLParser):
    """As <table> do relatório: título (caption), linhas do cabeçalho e do corpo, com o texto de cada célula."""
    def __init__(self):
        super().__init__()
        self.tabelas, self.parte, self.linha, self.celula, self.no_titulo = [], None, None, None, False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tabelas.append({"titulo": "", "cabecalho": [], "linhas": []})
            self.parte = "linhas"
        elif tag in ("thead", "tbody"):
            self.parte = "cabecalho" if tag == "thead" else "linhas"
        elif tag == "caption":
            self.no_titulo = True
        elif tag == "tr":
            self.linha = []
        elif tag in ("td", "th"):
            self.celula = []
            self.colunas = int(dict(attrs).get("colspan", 1))

    def handle_endtag(self, tag):
        if tag == "caption":
            self.no_titulo = False
        elif tag in ("td", "th") and self.celula is not None:
            self.linha += [" ".join("".join(self.celula).split())] * self.colunas
            self.celula = None
        elif tag == "tr" and self.linha is not None:
            self.tabelas[-1][self.parte].append(self.linha)
            self.linha = None

    def handle_data(self, data):
        if self.no_titulo:
            self.tabelas[-1]["titulo"] += data
        elif self.celula is not None:
            self.celula.append(data)


def numeros_da_celula(texto):
    """Os números de uma célula ('2,4 / 5,1 px' -> [2.4, 5.1]; '−0,1' -> [-0.1]; '3,8*' -> [3.8])."""
    return [float(n.replace("−", "-").replace(",", ".")) for n in re.findall(r"[−-]?\d+(?:,\d+)?", texto)]


def dados_resultados():
    import experimentos as ex
    leitor = _Tabelas()
    with open(TABELAS_RELATORIO, encoding="utf-8") as f:
        leitor.feed(f.read())
    tabelas = {}
    for t in leitor.tabelas:
        titulo = " ".join(t["titulo"].split())
        n = re.match(r"Tabela (\d+)\.", titulo)
        if n:
            tabelas[n.group(1)] = {"titulo": titulo, "cabecalho": t["cabecalho"],
                                   "linhas": [[{"texto": c, "numeros": numeros_da_celula(c)} for c in linha]
                                              for linha in t["linhas"]]}
    if sorted(tabelas) != ["1", "2", "3", "4"]:
        raise SystemExit(f"Esperava as Tabelas 1 a 4 no relatório, achei {sorted(tabelas)}")
    erro_k = {}
    with open(os.path.join(ex.OUT, "predicao", "erro_k.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            erro_k.setdefault(r["cenario"], {}).setdefault(r["modelo"], []).append(
                {c: numero(r[c]) for c in ("k", "pares", "mediana", "p90", "raio", "dentro_pct")})
    oclusao = []
    with open(os.path.join(ex.OUT, "oclusao", "tabela_oclusao.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            oclusao.append({c: numero(v) for c, v in r.items()})
    return {"tabelas": tabelas, "erro_k": erro_k, "oclusao": oclusao,
            "fontes": {"tabelas": TABELAS_RELATORIO, "erro_k": "output/experimentos/predicao/erro_k.csv",
                       "oclusao": "output/experimentos/oclusao/tabela_oclusao.csv"}}


def nan_para_none(x):
    """O JSON não tem NaN: vira null."""
    if isinstance(x, float) and x != x:
        return None
    if isinstance(x, dict):
        return {k: nan_para_none(v) for k, v in x.items()}
    if isinstance(x, list):
        return [nan_para_none(v) for v in x]
    return x


def gerar_dados():
    for nome in TRECHOS:
        escrever_json(f"{nome}.json", dados_trecho(nome))
    sim = dados_simulacao()
    escrever_json("simulacao.json", sim)
    print(f"    gravidade {sim['gravidade']:.0f} px/s² (mediana de {len(sim['gravidade_voos'])} voos), "
          f"quique no q{sim['quique_q']:.2f}: "
          f"{sim['vy_antes']:.0f} -> {sim['vy_depois']:.0f} px/s (restituição {sim['restituicao']:.2f})")
    escrever_json("resultados.json", nan_para_none(dados_resultados()))


def conferir_videos():
    """O quadro i do MP4 é o quadro q0 + i do MOV: o detector, rodado no quadro decodificado, acha a bola junto ao
    candidato do cache nesse quadro, e não nos vizinhos. A compressão muda um pouco a cor e, num quadro ou outro,
    tira a bola borrada da faixa HSV; esses quadros entram na contagem, mas não na distância."""
    import cv2
    import numpy as np
    from detector import ColorBallDetector
    for nome, (_, q0, q1, _) in TRECHOS.items():
        with open(os.path.join(DADOS, f"{nome}.json"), encoding="utf-8") as f:
            d = json.load(f)
        cap = cv2.VideoCapture(os.path.join(VIDEOS, f"{nome}.mp4"))
        dist = {-1: [], 0: [], 1: []}
        perdidos = conferidos = 0
        for i in range(q1 - q0 + 1):
            ok, fr = cap.read()
            k = q0 + i
            if not ok or i % 5 or len(d["cands"][k - d["pre"]]) != 1:     # um quadro a cada 5, com só a bola
                continue
            conferidos += 1
            novos = ColorBallDetector().detect(fr)[0]
            if not novos:
                perdidos += 1
                continue
            for s in dist:
                cache = d["cands"][k + s - d["pre"]] if k + s <= q1 else []
                if len(cache) == 1:
                    dist[s].append(min(np.hypot(c.x - cache[0][0], c.y - cache[0][1]) for c in novos))
        cap.release()
        mesmo, vizinho = np.median(dist[0]), min(np.median(dist[-1]), np.median(dist[1]))
        print(f"{nome}: {conferidos} quadros conferidos; distância mediana ao cache {mesmo:.2f} px no mesmo quadro "
              f"e {vizinho:.1f} px no vizinho; bola fora da faixa depois da compressão em {perdidos}")
        if not mesmo < 1 < vizinho:
            raise SystemExit(f"{nome}: o vídeo não bate com o cache quadro a quadro")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="etapa")
    p = sub.add_parser("fontes", help="extrai as fontes do PPTX do modelo")
    p.add_argument("--pptx", default=None, help=f"caminho do PPTX (padrão: {MODELO_PPTX} na raiz)")
    sub.add_parser("figuras", help="miniaturas dos vídeos e a Figura 2 no fundo escuro")
    sub.add_parser("videos", help="trechos das demonstrações em H.264")
    sub.add_parser("dados", help="candidatos, anotação, simulação e resultados em JSON")
    args = ap.parse_args()
    os.chdir(RAIZ)                          # os caminhos dos vídeos e dos caches são relativos à raiz
    etapas = [args.etapa] if args.etapa else ["fontes", "figuras", "videos", "dados"]
    if "fontes" in etapas:
        extrair_fontes(getattr(args, "pptx", None))
    if "figuras" in etapas:
        gerar_figuras()
    if "videos" in etapas:
        gerar_videos()
    if "dados" in etapas:
        gerar_dados()
    if "videos" in etapas or "dados" in etapas:
        if all(os.path.exists(os.path.join(VIDEOS, f"{n}.mp4")) and os.path.exists(os.path.join(DADOS, f"{n}.json"))
               for n in TRECHOS):
            conferir_videos()


if __name__ == "__main__":
    main()
