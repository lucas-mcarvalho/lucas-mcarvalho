#!/usr/bin/env python3
"""Gera os cards de estatísticas do perfil (SVG) a partir da API GraphQL do GitHub.

Uso: GITHUB_TOKEN=... python3 scripts/stats.py <usuario> <pasta_de_saida>

Sem dependências externas: só a biblioteca padrão do Python.
"""

import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

API = "https://api.github.com/graphql"

# Repositórios que não representam código (configurações, anotações, o próprio perfil).
IGNORAR_REPOS = {"dotfiles", "dotfiles2", "hyprdots", "obsidian_vault"}
# Linguagens de infraestrutura/scripts auxiliares que distorcem o gráfico.
IGNORAR_LINGUAGENS = {"Dockerfile", "PowerShell", "Batchfile", "Makefile", "Procfile", "Nix"}

# Paleta Tokyo Night
BG1, BG2 = "#1a1b26", "#24283b"
BORDA = "#2f3549"
TEXTO = "#c0caf5"
SUAVE = "#787c99"
AZUL, ROXO, CIANO = "#7aa2f7", "#bb9af7", "#7dcfff"
VERDE, AMARELO, VERMELHO, LARANJA = "#9ece6a", "#e0af68", "#f7768e", "#ff9e64"
FONTE = "'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif"

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# Ícones Octicons (16x16)
ICONES = {
    "commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "issue": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
    "flame": "M9.533.753V.752c.217 2.385 1.463 3.626 2.653 4.81C13.37 6.74 14.498 7.863 14.498 10c0 3.459-3.141 6-6.498 6-3.355 0-6.5-2.54-6.5-6 0-1.66.913-3.143 2.225-4.09.326-.235.79-.139.993.21.355.61.702 1.17 1.172 1.53C6.31 6.124 6.993 4.48 7.443 2.97c.257-.86.425-1.675.535-2.3.08-.448.546-.71.97-.524l.585.607ZM4.21 7.708c-.616.678-1.21 1.556-1.21 2.292 0 2.533 2.363 4.5 5 4.5 2.636 0 4.998-1.967 4.998-4.5 0-1.535-.73-2.304-1.866-3.428l-.084-.083c-.953-.94-2.11-2.08-2.663-3.94-.153.548-.334 1.13-.553 1.725-.534 1.448-1.316 2.98-2.494 3.83-.322.232-.776.172-1.028-.13-.04-.047-.074-.098-.1-.155Z",
    "calendar": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Zm10.75-4H2.75a.25.25 0 0 0-.25.25V6h11V3.75a.25.25 0 0 0-.25-.25Z",
}


def graphql(token, query, variables=None):
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats-script"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise SystemExit(f"Erro na API do GitHub: {payload['errors']}")
    return payload["data"]


def coletar(token, login):
    q = """
    query($login: String!, $cursor: String) {
      user(login: $login) {
        name login createdAt
        followers { totalCount }
        pullRequests { totalCount }
        issues { totalCount }
        repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
        repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $cursor) {
          totalCount
          pageInfo { hasNextPage endCursor }
          nodes {
            name stargazerCount
            languages(first: 12, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { contributionCount date } }
          }
        }
      }
    }"""
    repos, cursor = [], None
    while True:
        user = graphql(token, q, {"login": login, "cursor": cursor})["user"]
        repos += user["repositories"]["nodes"]
        info = user["repositories"]["pageInfo"]
        if not info["hasNextPage"]:
            break
        cursor = info["endCursor"]

    # Commits de todos os anos desde a criação da conta
    inicio = int(user["createdAt"][:4])
    hoje = dt.datetime.now(dt.timezone.utc)
    partes = []
    for ano in range(inicio, hoje.year + 1):
        partes.append(
            f'y{ano}: contributionsCollection(from: "{ano}-01-01T00:00:00Z", to: "{ano}-12-31T23:59:59Z") '
            "{ totalCommitContributions restrictedContributionsCount }"
        )
    anos = graphql(token, f'query($login: String!) {{ user(login: $login) {{ {" ".join(partes)} }} }}', {"login": login})["user"]
    commits = sum(v["totalCommitContributions"] for v in anos.values())

    return user, repos, commits


def dias_do_calendario(user):
    dias = []
    for semana in user["contributionsCollection"]["contributionCalendar"]["weeks"]:
        for d in semana["contributionDays"]:
            dias.append((dt.date.fromisoformat(d["date"]), d["contributionCount"]))
    return dias


def sequencias(dias):
    atual = maior = corrida = 0
    for _, n in dias:
        corrida = corrida + 1 if n > 0 else 0
        maior = max(maior, corrida)
    # A sequência atual não se quebra só porque hoje ainda não teve contribuição.
    seq = list(dias)
    if seq and seq[-1][1] == 0:
        seq = seq[:-1]
    for _, n in reversed(seq):
        if n == 0:
            break
        atual += 1
    return atual, maior


def fmt(n):
    if n >= 10000:
        return f"{n / 1000:.1f}k".replace(".0k", "k").replace(".", ",")
    return f"{n:,}".replace(",", ".")


def moldura(largura, altura, titulo, corpo, subtitulo=""):
    sub = (
        f'<text x="{largura - 25}" y="38" text-anchor="end" class="sub">{escape(subtitulo)}</text>'
        if subtitulo else ""
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}" role="img" aria-label="{escape(titulo)}">
<title>{escape(titulo)}</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{BG1}"/><stop offset="100%" stop-color="{BG2}"/>
  </linearGradient>
  <linearGradient id="acento" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{AZUL}"/><stop offset="50%" stop-color="{ROXO}"/><stop offset="100%" stop-color="{CIANO}"/>
  </linearGradient>
</defs>
<style>
  text {{ font-family: {FONTE}; }}
  .titulo {{ font-size: 17px; font-weight: 700; fill: {TEXTO}; }}
  .sub {{ font-size: 12px; fill: {SUAVE}; }}
  .rotulo {{ font-size: 12.5px; fill: {SUAVE}; }}
  .valor {{ font-size: 21px; font-weight: 700; fill: {TEXTO}; }}
  .pequeno {{ font-size: 11px; fill: {SUAVE}; }}
  .lang {{ font-size: 12.5px; fill: {TEXTO}; }}
  .pct {{ font-size: 12px; fill: {SUAVE}; }}
  .surge {{ opacity: 0; animation: surgir .6s ease-out forwards; }}
  .cresce {{ transform-box: fill-box; transform-origin: bottom; transform: scaleY(0); animation: crescer .8s ease-out forwards; }}
  .estica {{ transform-box: fill-box; transform-origin: left; transform: scaleX(0); animation: esticar 1s ease-out forwards; }}
  @keyframes surgir {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
  @keyframes crescer {{ to {{ transform: scaleY(1); }} }}
  @keyframes esticar {{ to {{ transform: scaleX(1); }} }}
</style>
<rect x="0.5" y="0.5" width="{largura - 1}" height="{altura - 1}" rx="12" fill="url(#bg)" stroke="{BORDA}"/>
<rect x="25" y="52" width="40" height="3" rx="1.5" fill="url(#acento)"/>
<text x="25" y="38" class="titulo">{escape(titulo)}</text>
{sub}
{corpo}
</svg>
"""


def card_visao_geral(user, repos, commits, dias):
    atual, maior = sequencias(dias)
    estrelas = sum(r["stargazerCount"] for r in repos)
    contrib_ano = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    metricas = [
        ("calendar", AZUL, "Contribuições (12 meses)", contrib_ano),
        ("commit", ROXO, "Commits no total", commits),
        ("repo", CIANO, "Repositórios públicos", len(repos)),
        ("pr", VERDE, "Pull requests", user["pullRequests"]["totalCount"]),
        ("flame", LARANJA, "Sequência atual (dias)", atual),
        ("flame", VERMELHO, "Maior sequência (dias)", maior),
        ("star", AMARELO, "Estrelas recebidas", estrelas),
        ("people", AZUL, "Seguidores", user["followers"]["totalCount"]),
    ]
    corpo, col_w, lin_h = [], 225, 58
    for i, (icone, cor, rotulo, valor) in enumerate(metricas):
        x = 25 + (i % 2) * col_w
        y = 78 + (i // 2) * lin_h
        corpo.append(
            f'<g class="surge" style="animation-delay:{i * 90}ms">'
            f'<rect x="{x}" y="{y}" width="34" height="34" rx="9" fill="{cor}" fill-opacity="0.13"/>'
            f'<path transform="translate({x + 9} {y + 9})" fill="{cor}" d="{ICONES[icone]}"/>'
            f'<text x="{x + 46}" y="{y + 14}" class="rotulo">{escape(rotulo)}</text>'
            f'<text x="{x + 46}" y="{y + 36}" class="valor">{fmt(valor)}</text>'
            "</g>"
        )
    return moldura(475, 78 + 4 * lin_h + 10, "Visão geral", "\n".join(corpo), f"@{user['login']}")


def card_linguagens(repos, total=8):
    # Cada repositório contribui com a raiz quadrada do volume de cada linguagem,
    # para que um único projeto com arquivos gerados/vendorizados não domine o card.
    soma, cores = {}, {}
    for r in repos:
        if r["name"].lower() in IGNORAR_REPOS or r["name"].lower() == "lucas-mcarvalho":
            continue
        for e in r["languages"]["edges"]:
            nome = e["node"]["name"]
            if nome in IGNORAR_LINGUAGENS:
                continue
            soma[nome] = soma.get(nome, 0) + e["size"] ** 0.5
            cores[nome] = e["node"]["color"] or SUAVE
    tudo = sum(soma.values()) or 1
    top = sorted(soma.items(), key=lambda kv: kv[1], reverse=True)[:total]
    maior = top[0][1] if top else 1

    largura, barra_w = 400, 350
    corpo = []
    for i, (nome, v) in enumerate(top):
        y = 88 + i * 29
        w = barra_w * v / maior
        pct = f"{100 * v / tudo:.1f}".replace(".", ",")
        corpo.append(
            f'<g class="surge" style="animation-delay:{i * 80}ms">'
            f'<circle cx="31" cy="{y - 4}" r="5" fill="{cores[nome]}"/>'
            f'<text x="43" y="{y}" class="lang">{escape(nome)}</text>'
            f'<text x="{25 + barra_w}" y="{y}" text-anchor="end" class="pct">{pct}%</text>'
            f'<rect x="25" y="{y + 7}" width="{barra_w}" height="5" rx="2.5" fill="{BORDA}"/>'
            f'<rect class="estica" style="animation-delay:{200 + i * 80}ms" x="25" y="{y + 7}" width="{w:.1f}" height="5" rx="2.5" fill="{cores[nome]}"/>'
            "</g>"
        )
    altura = 78 + 4 * 58 + 10
    return moldura(largura, altura, "Linguagens mais usadas", "\n".join(corpo), "repositórios públicos")


def card_atividade(dias):
    # Agrupa o último ano em semanas (o calendário do GitHub começa no domingo).
    semanas = []
    for i in range(0, len(dias), 7):
        bloco = dias[i:i + 7]
        semanas.append((bloco[0][0], sum(n for _, n in bloco)))
    semanas = semanas[-53:]
    total = sum(n for _, n in dias)
    melhor_dia = max(dias, key=lambda d: d[1]) if dias else (dt.date.today(), 0)
    ativos = sum(1 for _, n in dias if n > 0)

    largura, altura = 900, 268
    x0, y0, area_w, area_h = 45, 78, 830, 120
    bruto = max((n for _, n in semanas), default=1) or 1
    passo_escala = next(p for p in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 10**9) if p * 4 >= bruto)
    pico = passo_escala * 4
    passo = area_w / len(semanas)
    bw = max(passo - 4, 2)

    corpo = []
    # Linhas de grade e escala
    for k in range(0, 5):
        y = y0 + area_h - area_h * k / 4
        corpo.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + area_w}" y2="{y:.1f}" stroke="{BORDA}" stroke-dasharray="{"0" if k == 0 else "3 4"}"/>')
        corpo.append(f'<text x="{x0 - 8}" y="{y + 4:.1f}" text-anchor="end" class="pequeno">{passo_escala * k}</text>')
    corpo.append(
        '<defs><linearGradient id="barra" x1="0" y1="1" x2="0" y2="0">'
        f'<stop offset="0%" stop-color="{AZUL}"/><stop offset="100%" stop-color="{ROXO}"/></linearGradient></defs>'
    )
    mes_anterior = None
    for i, (inicio, n) in enumerate(semanas):
        x = x0 + i * passo + (passo - bw) / 2
        h = area_h * n / pico
        if n > 0:
            h = max(h, 3)
            corpo.append(
                f'<rect class="cresce" style="animation-delay:{i * 12}ms" x="{x:.1f}" y="{y0 + area_h - h:.1f}" '
                f'width="{bw:.1f}" height="{h:.1f}" rx="2" fill="url(#barra)"><title>Semana de {inicio:%d/%m/%Y}: {n}</title></rect>'
            )
        if inicio.month != mes_anterior and inicio.day <= 7:
            corpo.append(f'<text x="{x:.1f}" y="{y0 + area_h + 18}" class="pequeno">{MESES[inicio.month - 1]}</text>')
        mes_anterior = inicio.month if inicio.day <= 7 else mes_anterior

    rodape = [
        (AZUL, f"{fmt(total)} contribuições"),
        (ROXO, f"{ativos} dias ativos"),
        (CIANO, f"melhor dia: {melhor_dia[1]} em {melhor_dia[0]:%d/%m/%Y}"),
    ]
    x = x0
    for cor, txt in rodape:
        corpo.append(f'<circle cx="{x + 4}" cy="{altura - 26}" r="4" fill="{cor}"/>')
        corpo.append(f'<text x="{x + 14}" y="{altura - 22}" class="rotulo">{escape(txt)}</text>')
        x += 14 + len(txt) * 6.9 + 26
    return moldura(largura, altura, "Contribuições por semana", "\n".join(corpo), "últimos 12 meses")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    login, saida = sys.argv[1], sys.argv[2]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Defina GITHUB_TOKEN.")
    user, repos, commits = coletar(token, login)
    dias = dias_do_calendario(user)
    os.makedirs(saida, exist_ok=True)
    cards = {
        "stats-overview.svg": card_visao_geral(user, repos, commits, dias),
        "stats-languages.svg": card_linguagens(repos),
        "stats-activity.svg": card_atividade(dias),
    }
    for nome, svg in cards.items():
        with open(os.path.join(saida, nome), "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"gerado {nome}")


if __name__ == "__main__":
    main()
