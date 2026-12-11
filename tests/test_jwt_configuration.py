import pytest

from config import resolve_jwt_secret


def test_missing_development_secret_is_ephemeral():
    with pytest.warns(RuntimeWarning, match="temporary development key"):
        first = resolve_jwt_secret(None, "development")
    with pytest.warns(RuntimeWarning, match="temporary development key"):
        second = resolve_jwt_secret(None, "development")

    assert first != second
    assert len(first) >= 32


@pytest.mark.parametrize(
    "secret",
    [
        "short",
        "replace-with-strong-random-secret-key-at-least-32-chars",
        "this-is-a-placeholder-key-with-more-than-thirty-two-bytes",
    ],
)
def test_weak_or_placeholder_secret_is_rejected(secret):
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        resolve_jwt_secret(secret, "development")


def test_missing_production_secret_is_rejected():
    with pytest.raises(RuntimeError, match="production"):
        resolve_jwt_secret(None, "production")


def test_strong_secret_is_preserved():
    secret = "local-development-secret-with-at-least-32-bytes"

    assert resolve_jwt_secret(secret, "development") == secret
