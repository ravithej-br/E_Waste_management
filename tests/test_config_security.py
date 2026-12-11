import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _import_config_with_secret(secret, cors_origins=None):
    env = os.environ.copy()
    env["ENVIRONMENT"] = "production"
    env["JWT_SECRET_KEY"] = secret
    if cors_origins is not None:
        env["CORS_ORIGINS"] = cors_origins
    return subprocess.run(
        [sys.executable, "-c", "import config"],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def test_production_rejects_missing_or_placeholder_jwt_secret():
    for secret in ("", "short-secret", "replace-with-strong-random-secret-key-at-least-32-chars"):
        result = _import_config_with_secret(secret)
        assert result.returncode != 0
        if secret:
            assert "JWT_SECRET_KEY must be a non-placeholder" in result.stderr
        else:
            assert "JWT_SECRET_KEY must be configured in production" in result.stderr


def test_production_accepts_long_configured_jwt_secret():
    result = _import_config_with_secret("a" * 48)
    assert result.returncode == 0


def test_production_rejects_wildcard_cors():
    result = _import_config_with_secret("a" * 48, cors_origins="*")
    assert result.returncode != 0
    assert "explicit trusted origins" in result.stderr
