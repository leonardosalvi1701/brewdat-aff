"""GitHub: commits em multiplos repos, correlacionados com cards da sprint."""
from __future__ import annotations

import re
import subprocess
import time
from datetime import datetime, timedelta, timezone

import requests

from ..config import env, settings

# Padroes usuais de referencia a card na mensagem de commit:
#   AB#2680725   #2680725   [2680725]
CARD_REF = re.compile(r"(?:AB#|#|\[)\s*(\d{5,8})")


def _token() -> str:
    """GITHUB_TOKEN primeiro; sem ele, a sessao do `gh auth login`.

    Muita gente da squad ja tem o `gh` autenticado e nao tem token no .env.
    Ler PR so precisa de leitura, e a sessao do `gh` serve.
    """
    valor = env("GITHUB_TOKEN", required=False)
    if valor:
        return valor
    try:
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True,
                           timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired):
        r = None
    if r is not None and r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    raise RuntimeError("Sem GITHUB_TOKEN no .env e sem sessao do gh. "
                       "Rode `gh auth login` ou preencha GITHUB_TOKEN.")


class GitHubClient:
    def __init__(self, token: str | None = None):
        self.s = requests.Session()
        self.s.headers.update({
            "Authorization": f"Bearer {token or _token()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        esperado = settings().get("usuarios", {}).get("github", "").strip()
        if esperado:
            atual = self._get("https://api.github.com/user").get("login", "").strip()
            if atual.casefold() != esperado.casefold():
                raise RuntimeError(
                    f"GitHub autenticado como '{atual or 'desconhecido'}', mas "
                    f"config/usuarios.local.yaml espera '{esperado}'. Confira "
                    "GITHUB_TOKEN.")

    # Intervalo minimo entre buscas, pelos limites por minuto do GitHub: 10
    # para busca de codigo e 30 para busca de PR. Espacar antes e mais barato
    # que bater no limite e esperar a janela reabrir.
    INTERVALO_BUSCA = {"/search/code": 6.5, "/search/issues": 2.2}

    def _espacar(self, url: str) -> None:
        for trecho, intervalo in self.INTERVALO_BUSCA.items():
            if trecho in url:
                ultimo = getattr(self, "_ultima_busca", {}).get(trecho, 0.0)
                falta = intervalo - (time.monotonic() - ultimo)
                if falta > 0:
                    time.sleep(falta)
                self.__dict__.setdefault("_ultima_busca", {})[trecho] = time.monotonic()

    def _get(self, url: str, **params):
        for tentativa in range(3):
            self._espacar(url)
            r = self.s.get(url, params=params, timeout=60)
            limite = (r.status_code in (403, 429)
                      and ("rate limit" in r.text.lower()
                           or r.headers.get("X-RateLimit-Remaining") == "0"))
            if not limite or tentativa == 2:
                break
            # Limite estourado mesmo assim: espera o que o GitHub pedir, ate 65 s.
            if r.headers.get("Retry-After"):
                espera = int(r.headers["Retry-After"])
            else:
                reset = int(r.headers.get("X-RateLimit-Reset", "0") or 0)
                espera = reset - int(time.time()) + 1
            time.sleep(max(1, min(65, espera)))
        r.raise_for_status()
        return r.json()

    def commits(self, repo: str, since_days: int | None = None,
                author: str | None = None, branch: str | None = None) -> list[dict]:
        cfg = settings()["github"]
        days = since_days if since_days is not None else cfg.get("janela_dias", 14)
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        params = {"since": since, "per_page": 100}
        if author:
            params["author"] = author
        if branch:
            params["sha"] = branch
        out, page = [], 1
        while True:
            batch = self._get(f"https://api.github.com/repos/{repo}/commits",
                              page=page, **params)
            if not batch:
                break
            out.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return [self._normalize(repo, c) for c in out]

    def _normalize(self, repo: str, c: dict) -> dict:
        msg = c["commit"]["message"]
        return {
            "repo": repo,
            "sha": c["sha"][:10],
            "author": (c["commit"]["author"] or {}).get("name"),
            "date": (c["commit"]["author"] or {}).get("date"),
            "message": msg.splitlines()[0],
            "body": "\n".join(msg.splitlines()[1:]).strip(),
            "url": c.get("html_url"),
            "cards": sorted(set(CARD_REF.findall(msg))),
        }

    def commits_all_repos(self, since_days: int | None = None) -> list[dict]:
        repos = settings()["github"]["repos"]
        out = []
        for repo in repos:
            try:
                out.extend(self.commits(repo, since_days=since_days))
            except requests.HTTPError as exc:
                out.append({"repo": repo, "error": str(exc)})
        return out

    @staticmethod
    def group_by_card(commits: list[dict]) -> dict[str, list[dict]]:
        """Correlaciona commits com cards. Commits sem referencia caem em '_sem_card'."""
        grouped: dict[str, list[dict]] = {}
        for c in commits:
            keys = c.get("cards") or ["_sem_card"]
            for k in keys:
                grouped.setdefault(k, []).append(c)
        return grouped

    def _paginado(self, url: str) -> list[dict]:
        out, page = [], 1
        while True:
            batch = self._get(url, per_page=100, page=page)
            out.extend(batch)
            if len(batch) < 100:
                return out
            page += 1

    def pull(self, repo: str, numero: int) -> dict:
        """Um PR inteiro para o snapshot: dados, arquivos com diff e commits."""
        from ..evidencias import resumo_pr
        base = f"https://api.github.com/repos/{repo}/pulls/{numero}"
        return resumo_pr(self._get(base), self._paginado(f"{base}/files"),
                         self._paginado(f"{base}/commits"))

    def buscar_codigo(self, consulta: str) -> list[str]:
        """Caminhos de arquivo que casam com a busca de codigo do GitHub."""
        data = self._get("https://api.github.com/search/code", q=consulta, per_page=30)
        return [i["path"] for i in data.get("items", [])]

    def buscar_prs(self, consulta: str) -> list[int]:
        data = self._get("https://api.github.com/search/issues", q=consulta, per_page=20)
        return [i["number"] for i in data.get("items", []) if i.get("pull_request")]

    def commits_no_caminho(self, repo: str, caminho: str, desde: str, ate: str) -> list[dict]:
        return self._get(f"https://api.github.com/repos/{repo}/commits", path=caminho,
                         since=desde, until=ate, per_page=50)

    def prs_do_commit(self, repo: str, sha: str) -> list[int]:
        data = self._get(f"https://api.github.com/repos/{repo}/commits/{sha}/pulls")
        return [d["number"] for d in data]

    def files_changed(self, repo: str, sha: str) -> list[str]:
        data = self._get(f"https://api.github.com/repos/{repo}/commits/{sha}")
        return [f["filename"] for f in data.get("files", [])]
