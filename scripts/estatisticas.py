"""Busca os dados do perfil no GitHub e desenha assets/estatisticas.svg.

Roda sozinho pelo GitHub Actions. Não precisa instalar nada.
"""
import json
import os
import sys
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

from desenho import BORDA, CLARO, PAINEL, ROXO, SUAVE, largura, svg, texto

SAIDA = Path(__file__).resolve().parent.parent / "assets"
IGNORAR = set()  # linguagens que não devem aparecer, ex.: {"HTML", "CSS"}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
CORES = ["#8b5cf6", "#c4a1ff", "#5b34b5", "#e58fd0", "#6e7681"]

CONSULTA = """query($login:String!,$depois:String){user(login:$login){
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
repositories(first:100,after:$depois,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
pageInfo{hasNextPage endCursor}
nodes{languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


def buscar(login, token):
    depois, langs, user = None, {}, None
    while True:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            json.dumps({"query": CONSULTA, "variables": {"login": login, "depois": depois}}).encode(),
            {"Authorization": f"Bearer {token}", "User-Agent": "perfil-estatisticas"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.load(r)
        if resp.get("errors") or not (resp.get("data") or {}).get("user"):
            sys.exit(f"O GitHub não devolveu os dados: {resp.get('errors')}")
        user = resp["data"]["user"]
        for repo in user["repositories"]["nodes"]:
            for e in repo["languages"]["edges"]:
                langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
        pag = user["repositories"]["pageInfo"]
        if not pag["hasNextPage"]:
            break
        depois = pag["endCursor"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    semanas = [[(d["date"], d["contributionCount"]) for d in s["contributionDays"]] for s in cal["weeks"]]
    return {"total": cal["totalContributions"], "semanas": semanas,
            "repos": user["repositories"]["totalCount"], "langs": langs}


def num(n):
    return f"{n:,}".replace(",", ".")


def fundo(h):
    return f'<rect x="1" y="1" width="998" height="{h - 2}" rx="10" fill="{PAINEL}" stroke="{BORDA}" stroke-width="2"/>'


def grafico(d):
    # contribuições por semana
    corpo = fundo(430) + texto("Contribuições no último ano", 36, 54, 27, CLARO, "forte")
    corpo += texto(f"{num(d['total'])} no total", 964, 54, 25, SUAVE, ancora="fim")
    vals = [sum(c for _, c in s) for s in d["semanas"]]
    passo, base, topo = 928 / len(vals), 230, max(vals + [1])
    ultimo, visto = -99, None
    for i, (v, s) in enumerate(zip(vals, d["semanas"])):
        x, h = 36 + i * passo, max(3, 140 * v / topo)
        corpo += f'<rect class="s" x="{x:.1f}" y="{base - h:.1f}" width="{passo - 4:.1f}" height="{h:.1f}" rx="2" fill="{ROXO if v else BORDA}"/>'
        mes = date.fromisoformat(s[0][0]).month
        if mes != visto and x - ultimo > 60 and x < 925:
            corpo += texto(MESES[mes - 1], x, base + 32, 22, SUAVE)
            ultimo = x
        visto = mes

    # linguagens
    itens = sorted(((k, v) for k, v in d["langs"].items() if k not in IGNORAR), key=lambda t: -t[1])
    soma = sum(v for _, v in itens) or 1
    if len(itens) > 5:
        itens = itens[:4] + [("Outras", sum(v for _, v in itens[4:]))]
    corpo += texto("Linguagens", 36, 318, 27, CLARO, "forte")
    rotulos = [f"{k} {'<1' if 100 * v / soma < 1 else f'{100 * v / soma:.0f}'}%" for k, v in itens]
    tam = 22
    while sum(largura(r, tam) + 41 for r in rotulos) > 960:  # nomes longos: diminui até caber
        tam -= 1
    x, lx = 36, 36
    for (_, v), rotulo, cor in zip(itens, rotulos, CORES):
        w = 928 * v / soma
        corpo += f'<rect x="{x:.1f}" y="338" width="{max(w - 3, 1):.1f}" height="14" fill="{cor}"/>'
        corpo += f'<circle cx="{lx + 7:.1f}" cy="386" r="7" fill="{cor}"/>' + texto(rotulo, lx + 21, 394, tam, SUAVE)
        x += w
        lx += largura(rotulo, tam) + 41
    css = f".s{{transform-origin:0 {base}px;animation:s .9s ease-out both}}@keyframes s{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}"
    alt = f"{num(d['total'])} contribuições no último ano. Linguagens: " + ", ".join(k for k, _ in itens)
    return svg(1000, 430, corpo, css, escape(alt, quote=True))


def espera():
    return svg(1000, 110, fundo(110) + texto("As estatísticas aparecem depois da primeira atualização.", 500, 64, 25, SUAVE, ancora="meio"))


if __name__ == "__main__":
    dados = buscar(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "estatisticas.svg").write_text(grafico(dados), encoding="utf-8")
    print(f"Pronto: {dados['total']} contribuições, {dados['repos']} repositórios.")
