"""Central credential loader for the book-market-analysis pipeline.

Secrets are NEVER hardcoded in source. They are resolved in this order:
  1. Real OS environment variables (CI / shell `export` / PowerShell `$env:`).
  2. A local, git-ignored `.secrets.env` file at the repo root (KEY=VALUE lines).

Required keys:
  ALADDIN_KEY          Aladdin TTB Open API key
  NAVER_CLIENT_ID      Naver Developers DataLab client id
  NAVER_CLIENT_SECRET  Naver Developers DataLab client secret
  KOSIS_API_KEY        KOSIS Open API key (base64-encoded form)

Usage:
    from credentials import get_secret
    ALADDIN_KEY = get_secret("ALADDIN_KEY")
"""
import os

_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
_SECRETS_PATH = os.path.join(_REPO_ROOT, ".secrets.env")

_cache = None


def _load_secrets_file():
    global _cache
    if _cache is not None:
        return _cache
    _cache = {}
    if os.path.exists(_SECRETS_PATH):
        with open(_SECRETS_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                _cache[key.strip()] = val.strip().strip('"').strip("'")
    return _cache


def get_secret(name, required=True):
    """Return a secret by name. Env var wins, then .secrets.env."""
    if name in os.environ and os.environ[name]:
        return os.environ[name]
    val = _load_secrets_file().get(name)
    if val:
        return val
    if required:
        raise RuntimeError(
            f"Missing credential '{name}'. Set it as an environment variable "
            f"or add it to {_SECRETS_PATH} (see .secrets.env.example)."
        )
    return None
