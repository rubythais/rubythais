"""Texto em curvas e cores usadas no gráfico."""
import json
from pathlib import Path

GLIFOS = json.loads((Path(__file__).parent / "glifos.json").read_text(encoding="utf-8"))

CLARO, SUAVE = "#f0f6fc", "#9198a1"  # textos
PAINEL, BORDA, ROXO = "#0d1117", "#30363d", "#8b5cf6"


def largura(txt, tam, fonte="texto"):
    f = GLIFOS[fonte]
    return sum(f.get(c, f["?"])[0] for c in txt) * tam / 1000


def texto(txt, x, y, tam, cor=CLARO, fonte="texto", ancora="inicio", extra=""):
    """Escreve em curvas, para aparecer igual em qualquer computador."""
    f = GLIFOS[fonte]
    w = largura(txt, tam, fonte)
    x -= {"inicio": 0, "meio": w / 2, "fim": w}[ancora]
    partes, avanco = [], 0
    for c in txt:
        adv, d = f.get(c, f["?"])
        if d:
            partes.append(f'<path transform="translate({avanco})" d="{d}"/>')
        avanco += adv
    return (f'<g {extra}><g fill="{cor}" transform="translate({x:.1f} {y:.1f}) '
            f'scale({tam / 1000:.4f})">{"".join(partes)}</g></g>')


def svg(w, h, corpo, css="", titulo=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{titulo}">'
            f'<title>{titulo}</title><style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'{corpo}</svg>\n')
