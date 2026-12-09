"""Confere o filtro e o rastreador da apresentação (apresentacao/js/kalman.js e tracker.js) contra o Python.

O tracker.js roda no Node sobre os candidatos dos três trechos da apresentação (apresentacao/dados/*.json), e o
tracker.BallTracker roda aqui sobre os mesmos candidatos, com o mesmo dt. O laço é o do rodar_rastreador() do
experimentos.py, que reproduz o log.csv do track.py. Em todos os quadros, os dois têm de dar o mesmo status e os
mesmos quadros no escuro, e a mesma medição, predição, estimativa, região de busca e candidatos descartados, até
1e-6 px.

Uso:  python tests/test_apresentacao.py      (precisa do Node 18 ou mais novo no PATH)
"""
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
from detector import Detection  # noqa: E402
from kalman import KalmanFilter  # noqa: E402
from tracker import BallTracker  # noqa: E402

TRECHOS = ("v04_jogada", "v03_rolando", "v02_quiques")
# (modelo, σd, max-dark, σm): os padrões do track.py, os extremos de σd do experimento (ii), um max-dark curto
# (a trilha se perde nos quiques e é readquirida) e os σm de 1 e 4 px
CONFIGS = [("cv", 800, 30, 2.0), ("ca", 6000, 20, 2.0),
           ("cv", 100, 30, 2.0), ("cv", 5000, 30, 2.0), ("ca", 200, 20, 2.0), ("ca", 80000, 20, 2.0),
           ("ca", 6000, 5, 2.0), ("cv", 800, 30, 1.0), ("ca", 6000, 20, 4.0)]
TOL = 1e-6

# Roda o tracker.js de cada trecho em cada configuração e devolve tudo em JSON
NODE = """
const [url_js, url_dados, pedido] = process.argv.slice(1);
const { rodar_rastreador } = await import(new URL("tracker.js", url_js));
const { readFileSync } = await import("node:fs");
const { trechos, configs } = JSON.parse(pedido);
const saida = {};
for (const nome of trechos) {
  const d = JSON.parse(readFileSync(new URL(`${nome}.json`, url_dados), "utf8"));
  saida[nome] = configs.map(([model, sigma_proc, max_dark, sigma_meas]) =>
    rodar_rastreador(d.cands, [model, sigma_proc, max_dark], 1 / d.fps, sigma_meas));
}
process.stdout.write(JSON.stringify(saida));
"""


def rodar_js():
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("o teste precisa do Node (https://nodejs.org) no PATH")
    pasta = RAIZ / "apresentacao"
    pedido = json.dumps({"trechos": TRECHOS, "configs": CONFIGS})
    feito = subprocess.run([node, "--input-type=module", "-e", NODE, (pasta / "js").as_uri() + "/",
                            (pasta / "dados").as_uri() + "/", pedido],
                           capture_output=True, text=True, encoding="utf-8", check=False)
    if feito.returncode != 0:
        raise RuntimeError(f"o Node falhou:\n{feito.stderr}")
    return json.loads(feito.stdout)


def rodar_python(d, cfg):
    model, sigma_proc, max_dark, sigma_meas = cfg
    tr = BallTracker(lambda: KalmanFilter(model, sigma_proc, sigma_meas), max_dark=max_dark)
    return [tr.step([Detection(c[0], c[1], c[2], 0, 0) for c in quadro], 1.0 / d["fps"]) for quadro in d["cands"]]


def perto(a, b):
    """Dois pontos (ou dois None) iguais até TOL."""
    if a is None or b is None:
        return a is None and b is None
    return len(a) == len(b) and all(abs(x - y) <= TOL for x, y in zip(a, b))


def comparar(py, js, rotulo):
    assert len(py) == len(js), (rotulo, len(py), len(js))
    for k, (p, j) in enumerate(zip(py, js)):
        onde = f"{rotulo}, quadro {k}"
        assert (p["status"], p["dark"]) == (j["status"], j["dark"]), (onde, p["status"], j["status"])
        for campo in ("meas", "pred", "est"):
            assert perto(p[campo], j[campo]), (onde, campo, p[campo], j[campo])
        assert len(p["rejected"]) == len(j["rejected"]), (onde, "rejected")
        assert all(perto(a, b) for a, b in zip(p["rejected"], j["rejected"])), (onde, "rejected")
        if p["gate"] is None or j["gate"] is None:
            assert p["gate"] is None and j["gate"] is None, (onde, "gate")
            continue
        (pc, pe, pa), (jc, je, ja) = p["gate"], j["gate"]
        assert perto(pc, jc) and perto(pe, je), (onde, "gate", p["gate"], j["gate"])
        if pe[0] - pe[1] > TOL:           # num círculo o ângulo é arbitrário; numa elipse vale a menos de 180°
            assert abs((pa - ja + 90) % 180 - 90) <= TOL, (onde, "ângulo", pa, ja)


def test_tracker_js_igual_ao_python():
    js = rodar_js()
    vistos = Counter()
    for nome in TRECHOS:
        with open(RAIZ / "apresentacao" / "dados" / f"{nome}.json", encoding="utf-8") as f:
            d = json.load(f)
        for cfg, saida_js in zip(CONFIGS, js[nome]):
            py = rodar_python(d, cfg)
            comparar(py, saida_js, f"{nome} {cfg}")
            vistos.update(o["status"] for o in py)
    # os quadros conferidos passam por todo o ciclo de vida da trilha
    assert set(vistos) == {"procurando", "medido", "no_escuro", "perdido", "nova_trilha"}, vistos
    return vistos


if __name__ == "__main__":
    vistos = test_tracker_js_igual_ao_python()
    print(f"apresentacao: OK ({len(TRECHOS)} trechos × {len(CONFIGS)} configurações; status: {dict(vistos)})")
