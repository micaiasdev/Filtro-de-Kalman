"""Geometria da mesa (Fase 4, Pessoa B).

Ferramenta simples para marcar, numa posição fixa de câmera, os **4 cantos do tampo**
e as **2 pontas da base da rede**. Os cliques são salvos em `mesa.json`, na resolução
original do vídeo; a Pessoa A usa esses pontos para montar o polígono do tampo, a linha
da rede e a homografia (pixels → metros, tampo de 2,74 × 1,525 m).

A câmera é fixa nos nossos clipes, então basta marcar uma vez por posição de câmera.

Uso:
    python src/mesa.py files/V04_pontos_take2_60fps.MOV --frame 0
    python src/mesa.py files/V04_pontos_take2_60fps.MOV --frame 100 --out mesa.json

Teclas:
    clique esquerdo  marca o próximo ponto (na ordem mostrada na tela)
    clique direito / Backspace  desfaz o último ponto
    s / Enter        salva o `mesa.json` (precisa dos 6 pontos)
    r                recomeça
    q / Esc          sai

Ordem dos pontos (traça o tampo no sentido horário, visto na imagem):
    fundo_esquerdo, fundo_direito, frente_direito, frente_esquerdo,
    rede_esquerda, rede_direita
"""
import argparse
import json
import os

import cv2
import numpy as np

# Ordem fixa dos cliques. "fundo" = lado mais longe da câmera; "frente" = lado mais perto.
LABELS = [
    ("fundo_esquerdo", "canto do fundo, a esquerda na imagem"),
    ("fundo_direito", "canto do fundo, a direita na imagem"),
    ("frente_direito", "canto da frente, a direita na imagem"),
    ("frente_esquerdo", "canto da frente, a esquerda na imagem"),
    ("rede_esquerda", "base da rede, ponta esquerda"),
    ("rede_direita", "base da rede, ponta direita"),
]
CORNERS = [lab for lab, _ in LABELS[:4]]

# Medidas oficiais, guardadas junto com os cliques para a Pessoa A usar na homografia.
TABLE_M = (2.74, 1.525)      # comprimento x largura do tampo
NET_HEIGHT_M = 0.1525        # altura da rede

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")


def to_display(x, y, scale):
    """Coordenada original -> coordenada da janela (multiplica pela escala)."""
    return int(round(x * scale)), int(round(y * scale))


def to_original(x, y, scale):
    """Coordenada da janela -> coordenada original (divide pela escala)."""
    return float(x) / scale, float(y) / scale


def fit_scale(width, height, max_width):
    """Escala para a janela caber em `max_width` (nunca aumenta a imagem)."""
    return min(1.0, float(max_width) / width) if width else 1.0


def missing_points(points):
    """Rótulos que ainda faltam marcar, na ordem."""
    return [lab for lab, _ in LABELS if lab not in points]


def save_mesa(path, data):
    """Grava o dicionário em JSON (UTF-8, indentado)."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_mesa(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_frame(source, frame_index):
    """Abre um vídeo (buscando o quadro) ou uma imagem e devolve o quadro BGR."""
    ext = os.path.splitext(source)[1].lower()
    if ext in IMAGE_EXT:
        img = cv2.imread(source)
        if img is None:
            raise SystemExit(f"Não consegui abrir a imagem {source}")
        return img
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise SystemExit(f"Não consegui abrir o vídeo {source}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if frame_index < 0 or (total and frame_index >= total):
        raise SystemExit(f"Quadro {frame_index} fora do vídeo (tem {total})")
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, img = cap.read()
    cap.release()
    if not ok:
        raise SystemExit(f"Não consegui ler o quadro {frame_index} de {source}")
    return img


def _draw(base, clicked, scale):
    view = base.copy()
    pts = {lab: to_display(xy[0], xy[1], scale) for lab, xy in clicked}
    if all(lab in pts for lab in CORNERS):
        poly = [pts[lab] for lab in CORNERS]
        cv2.polylines(view, [np.array(poly, dtype=np.int32)], True, (0, 200, 0), 2, cv2.LINE_AA)
    if "rede_esquerda" in pts and "rede_direita" in pts:
        cv2.line(view, pts["rede_esquerda"], pts["rede_direita"], (0, 0, 255), 2, cv2.LINE_AA)
    for i, (lab, _) in enumerate(LABELS):
        if lab not in pts:
            continue
        p = pts[lab]
        cor = (0, 200, 0) if lab in CORNERS else (0, 0, 255)
        cv2.circle(view, p, 5, cor, -1, cv2.LINE_AA)
        cv2.putText(view, str(i + 1), (p[0] + 6, p[1] - 6), 0, 0.5, (0, 0, 0), 2, cv2.LINE_AA)
        cv2.putText(view, str(i + 1), (p[0] + 6, p[1] - 6), 0, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return view


def _instruction(clicked):
    if len(clicked) < len(LABELS):
        return LABELS[len(clicked)][1]
    return "6/6 pontos - s/Enter salva, r recomeca, q sai"


def run(source, frame_index, out, max_width=1400):
    frame = read_frame(source, frame_index)
    h, w = frame.shape[:2]
    scale = fit_scale(w, h, max_width)
    base = cv2.resize(frame, (int(round(w * scale)), int(round(h * scale))),
                      interpolation=cv2.INTER_AREA) if scale < 1.0 else frame.copy()

    clicked = []          # [(rótulo, (x, y) na resolução original)]

    def on_mouse(event, x, y, flags, _):
        if event == cv2.EVENT_LBUTTONDOWN and len(clicked) < len(LABELS):
            clicked.append((LABELS[len(clicked)][0], to_original(x, y, scale)))
        elif event == cv2.EVENT_RBUTTONDOWN and clicked:
            clicked.pop()

    win = "mesa (clique esquerdo=marcar, direito=desfazer)"
    cv2.namedWindow(win, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(win, on_mouse)
    print(f"{w}x{h}, quadro {frame_index}. Pontos na ordem:")
    for i, (_, txt) in enumerate(LABELS, 1):
        print(f"  {i}. {txt}")

    while True:
        view = _draw(base, clicked, scale)
        cv2.rectangle(view, (0, 0), (view.shape[1], 26), (0, 0, 0), -1)
        cv2.putText(view, f"{len(clicked)}/6  {_instruction(clicked)}", (6, 18), 0, 0.5,
                    (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imshow(win, view)
        key = cv2.waitKey(20) & 0xFF
        if key in (13, ord("s")):
            if len(clicked) < len(LABELS):
                print(f"Faltam {len(LABELS) - len(clicked)} ponto(s); não salvei.")
                continue
            data = dict(source=source, frame=frame_index, width=w, height=h,
                        points={lab: [round(x, 2), round(y, 2)] for lab, (x, y) in clicked},
                        corners_order=CORNERS, table_m=list(TABLE_M), net_height_m=NET_HEIGHT_M)
            save_mesa(out, data)
            print(f"Salvo em {out}")
            break
        if key in (8, 127) and clicked:
            clicked.pop()
        elif key == ord("r"):
            clicked.clear()
        elif key in (27, ord("q")):
            print("Saiu sem salvar.")
            break
    cv2.destroyAllWindows()


def main():
    ap = argparse.ArgumentParser(description="Marca os 4 cantos do tampo e a base da rede.")
    ap.add_argument("source", help="vídeo (.MOV/.mp4) ou imagem de onde tirar o quadro")
    ap.add_argument("--frame", type=int, default=0, help="quadro a exibir (padrão 0)")
    ap.add_argument("--out", default="mesa.json", help="arquivo JSON de saída (padrão mesa.json)")
    ap.add_argument("--max-width", type=int, default=1400, help="largura máxima da janela")
    args = ap.parse_args()
    run(args.source, args.frame, args.out, args.max_width)


if __name__ == "__main__":
    main()
