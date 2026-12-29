#!/usr/bin/env python3
"""Regenera linguagens.svg a partir dos repositorios publicos do Migi-i.

Usa apenas a biblioteca padrao. Soma os bytes por extensao de arquivo,
excluindo vendor/, documentacao e o proprio repositorio de perfil,
do mesmo jeito que o calculo original do quadro.
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

USUARIO = "Migi-i"
API = "https://api.github.com"
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "linguagens.svg")

LINGUAGENS = {
    ".js": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript",
    ".html": "HTML", ".htm": "HTML", ".css": "CSS", ".scss": "SCSS",
    ".c": "C", ".h": "C", ".cpp": "C++", ".py": "Python",
    ".sql": "SQL", ".sh": "Shell", ".java": "Java", ".php": "PHP",
    ".rb": "Ruby", ".go": "Go", ".rs": "Rust", ".json": None,
}
CORES = ["#E8A2B8", "#A8C8E8", "#C9A227", "#8FC7AC", "#D9B8E6", "#F2C49B", "#E8B4A2", "#A2D8E8"]
IGNORAR_PASTAS = {"vendor", "node_modules", ".github", "docs"}


def buscar(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                "User-Agent": "atualizar-linguagens"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def coletar():
    bytes_por_linguagem = Counter()
    pagina = 1
    while True:
        repos = buscar(f"{API}/users/{USUARIO}/repos?per_page=100&page={pagina}")
        if not repos:
            break
        for repo in repos:
            if repo.get("fork") or repo["name"] == USUARIO:
                continue
            ramo = repo.get("default_branch", "main")
            arvore = buscar(f"{API}/repos/{USUARIO}/{repo['name']}/git/trees/{ramo}?recursive=1")
            for item in arvore.get("tree", []):
                if item.get("type") != "blob":
                    continue
                caminho = item["path"]
                partes = caminho.split("/")
                if any(p in IGNORAR_PASTAS for p in partes[:-1]):
                    continue
                nome = partes[-1].lower()
                if nome == "makefile":
                    linguagem = "Makefile"
                else:
                    linguagem = LINGUAGENS.get(os.path.splitext(nome)[1])
                if linguagem:
                    bytes_por_linguagem[linguagem] += item.get("size", 0)
        pagina += 1
    return bytes_por_linguagem


def gerar_svg(contagem):
    total = sum(contagem.values())
    if not total:
        raise SystemExit("Nenhum codigo encontrado, SVG nao alterado.")
    itens = contagem.most_common(8)
    altura = 92 + 38 * len(itens) + 30
    linhas = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="{altura}" '
        f'viewBox="0 0 {560} {altura}" font-family="Georgia, serif">',
        f'<rect x="4" y="4" width="552" height="{altura - 8}" rx="24" fill="#FFFBF2" '
        'stroke="#C9A227" stroke-width="3"/>',
        f'<rect x="14" y="14" width="532" height="{altura - 28}" rx="18" fill="none" '
        'stroke="#E8A2B8" stroke-width="1.5"/>',
        '<text x="280" y="46" text-anchor="middle" font-size="22" font-weight="bold" '
        'fill="#8A5A2B">❦ Linguagens mais usadas ❦</text>',
    ]
    for i, (linguagem, qtd) in enumerate(itens):
        pct = 100.0 * qtd / total
        y = 78 + 38 * i
        largura = max(8.0, 320.0 * pct / 100.0)
        pct_txt = f"{pct:.1f}".replace(".", ",") + "%"
        linhas.append(
            f'<text x="36" y="{y}" font-size="15" fill="#5B4636">{escape(linguagem)}</text>'
            f'<rect x="150" y="{y - 13}" width="320" height="14" rx="7" fill="#F3E6D8"/>'
            f'<rect x="150" y="{y - 13}" width="{largura:.1f}" height="14" rx="7" '
            f'fill="{CORES[i % len(CORES)]}"/>'
            f'<text x="482" y="{y}" font-size="15" font-weight="bold" '
            f'fill="#5B4636">{pct_txt}</text>'
        )
    linhas.append(
        f'<text x="280" y="{altura - 18}" text-anchor="middle" font-size="11" '
        'fill="#9A7B5F">porcentagem do código próprio nos repositórios públicos</text>'
    )
    linhas.append("</svg>")
    return "\n".join(linhas) + "\n", itens, total


def main():
    contagem = coletar()
    svg, itens, total = gerar_svg(contagem)
    with open(os.path.normpath(SAIDA), "w", encoding="utf-8") as f:
        f.write(svg)
    for linguagem, qtd in itens:
        print(f"{linguagem}: {100.0 * qtd / total:.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
