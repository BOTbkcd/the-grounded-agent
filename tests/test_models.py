import pytest

from grounded.models import model


def test_defaults_come_from_env_example(monkeypatch):
    for var in ("CHAT_MODEL", "JUDGE_MODEL", "EMBEDDING_MODEL", "EMBEDDING_DIMENSIONS"):
        monkeypatch.delenv(var, raising=False)
    assert model("chat").id
    assert model("judge").id
    emb = model("embedding")
    assert emb.id and emb.dimensions


def test_environment_overrides_the_default(monkeypatch):
    monkeypatch.setenv("CHAT_MODEL", "my-model")
    assert model("chat").id == "my-model"


def test_unknown_name_fails():
    with pytest.raises(KeyError):
        model("nope")
