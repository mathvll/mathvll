"""Coleta os números do perfil e grava em data/metrics.json.

Só vão para o arquivo totais e contagens por linguagem, nunca nomes de repositórios privados.

Tokens (variáveis de ambiente):
  GITHUB_TOKEN       contribuições públicas do perfil (o do próprio workflow basta)
  METRICS_TOKEN      leitura dos repositórios pessoais, inclusive privados
  METRICS_ORG_TOKEN  leitura dos repositórios da organização (se vazio, usa METRICS_TOKEN)

Se um token falhar ou só enxergar repositórios públicos, o último valor correto é mantido:
melhor um número de ontem do que um total errado.
"""

import json
import os
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "metrics.json"
LOGIN = os.environ.get("GITHUB_USERNAME") or "mathvll"
ORG = os.environ.get("GITHUB_ORG") or "HyppeSocial"
ACTIVE_DAYS = 30

REPOSITORIES = """
query($login: String!, $after: String) {
  %s(login: $login) {
    repositories(first: 100, after: $after, isFork: false%s) {
      pageInfo { hasNextPage endCursor }
      nodes { name isPrivate isArchived pushedAt primaryLanguage { name } }
    }
  }
}
"""
CONTRIBUTIONS = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
  }
}
"""


class SourceError(Exception):
    pass


def graphql(query: str, variables: dict, token: str | None) -> dict:
    if not token:
        raise SourceError("token não configurado")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-metrics"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        reason = "token inválido ou expirado" if exc.code == 401 else "falha na API"
        raise SourceError(f"{reason} (HTTP {exc.code})") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SourceError(f"falha de rede: {exc}") from exc
    if payload.get("errors"):
        raise SourceError(payload["errors"][0].get("message", "erro do GraphQL"))
    return payload["data"]


def fetch_repositories(kind: str, login: str, token: str | None) -> list[dict]:
    query = REPOSITORIES % (kind, ", ownerAffiliations: OWNER" if kind == "user" else "")
    nodes, after = [], None
    while True:
        owner = graphql(query, {"login": login, "after": after}, token)[kind]
        if not owner:
            raise SourceError(f"{login} não está acessível com este token")
        page = owner["repositories"]
        nodes += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    if not any(repo["isPrivate"] for repo in nodes):
        raise SourceError("o token só enxerga repositórios públicos")
    return nodes


def summarize(repos: list[dict], now: datetime) -> dict:
    cutoff = now - timedelta(days=ACTIVE_DAYS)

    def is_active(repo: dict) -> bool:
        # O repo do perfil recebe commits automáticos deste workflow, então não conta como ativo.
        if repo["isArchived"] or not repo["pushedAt"] or repo["name"] == LOGIN:
            return False
        return datetime.fromisoformat(repo["pushedAt"].replace("Z", "+00:00")) >= cutoff

    languages = Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"])
    return {
        "total": len(repos),
        "active": sum(map(is_active, repos)),
        "languages": dict(sorted(languages.items(), key=lambda item: (-item[1], item[0]))),
        "updatedAt": now.date().isoformat(),
    }


def main() -> None:
    now = datetime.now(timezone.utc)
    metrics = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else {}
    personal_token = os.environ.get("METRICS_TOKEN")
    org_token = os.environ.get("METRICS_ORG_TOKEN") or personal_token

    def contributions() -> dict:
        data = graphql(CONTRIBUTIONS, {"login": LOGIN}, os.environ.get("GITHUB_TOKEN"))
        calendar = data["user"]["contributionsCollection"]["contributionCalendar"]
        return {"lastYear": calendar["totalContributions"], "updatedAt": now.date().isoformat()}

    sources = {
        "personal": lambda: summarize(fetch_repositories("user", LOGIN, personal_token), now),
        "org": lambda: summarize(fetch_repositories("organization", ORG, org_token), now),
        "contributions": contributions,
    }
    stale = []
    for name, load in sources.items():
        try:
            metrics[name] = load()
        except SourceError as exc:
            if name not in metrics:
                raise SystemExit(f"Sem dados para '{name}' e sem valor anterior: {exc}")
            stale.append(name)
            print(f"::error::'{name}' não foi atualizado: {exc}. Mantido o valor de {metrics[name]['updatedAt']}.")

    metrics["activeDays"] = ACTIVE_DAYS
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"stale={' '.join(stale)}\n")
    print(json.dumps(metrics, ensure_ascii=False))


if __name__ == "__main__":
    main()
