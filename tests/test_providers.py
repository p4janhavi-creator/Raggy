import asyncio
import json
import math
import sys
import types

import httpx
import numpy as np
import pytest

from app.core.config import settings
from app.core.errors import ProviderError
from app.providers.embeddings.factory import get_embedder
from app.providers.embeddings.hf_api import HFApiEmbedder
from app.providers.embeddings.local import LocalEmbedder
from app.providers.llm.factory import get_llm
from app.providers.llm.groq import GroqProvider
from app.providers.llm.ollama import OllamaProvider

URL = "https://hf.test/{model}/extract"


def hf(handler, dim=4, token="tok"):
    return HFApiEmbedder("m/x", dim, token, URL, transport=httpx.MockTransport(handler))


def norm(v):
    return math.sqrt(sum(x * x for x in v))


# ---------- Hugging Face API embedder ----------

def test_hf_embeds_batch_normalises_and_sends_auth():
    seen = {}

    def handler(req):
        seen["url"], seen["auth"], seen["body"] = str(req.url), req.headers["authorization"], json.loads(req.content)
        return httpx.Response(200, json=[[3, 0, 4, 0], [0, 2, 0, 0]])

    out = hf(handler).embed(["a", "b"])
    assert seen["url"] == "https://hf.test/m/x/extract" and seen["auth"] == "Bearer tok"
    assert seen["body"]["inputs"] == ["a", "b"]
    assert out[0] == pytest.approx([0.6, 0, 0.8, 0]) and norm(out[1]) == pytest.approx(1)


def test_hf_empty_input_makes_no_call():
    assert hf(lambda r: pytest.fail("called")).embed([]) == []


@pytest.mark.parametrize("response,msg", [
    (httpx.Response(503, json={"error": "loading"}), "failed"),
    (httpx.Response(200, text="not json"), "failed"),
    (httpx.Response(200, json={"error": "x"}), "shape"),
    (httpx.Response(200, json=[[[0.1, 0.2, 0.3, 0.4]]]), "shape"),        # token-level 3D output
    (httpx.Response(200, json=[[0.1, 0.2, 0.3]]), "3-dim"),               # wrong size
    (httpx.Response(200, json=[[1, 0, 0, 0], [1, 0, 0, 0]]), "2 vectors for 1"),
])
def test_hf_bad_responses_become_provider_errors(response, msg):
    with pytest.raises(ProviderError) as e:
        hf(lambda r: response).embed(["x"])
    assert msg in e.value.message


def test_hf_requires_token():
    with pytest.raises(ProviderError, match="HF_API_TOKEN"):
        hf(lambda r: pytest.fail("called"), token="").embed(["x"])


def test_hf_network_error_does_not_leak_details():
    def boom(req):
        raise httpx.ConnectError("secret-host.internal refused")
    with pytest.raises(ProviderError) as e:
        hf(boom).embed(["x"])
    assert "secret-host" not in e.value.message


# ---------- local embedder ----------

def stub_sentence_transformers(monkeypatch, dim=4):
    loads = []

    class Model:
        def __init__(self, name):
            loads.append(name)

        def encode(self, texts, normalize_embeddings=True):
            return np.array([[1.0] * dim for _ in texts])

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=Model))
    return loads


def test_local_loads_lazily_once_and_normalises(monkeypatch):
    loads = stub_sentence_transformers(monkeypatch)
    e = LocalEmbedder("m/x", 4)
    assert loads == []                       # constructing does not load the model
    out = e.embed(["a", "b"]) and e.embed(["c"])
    assert loads == ["m/x"] and norm(out[0]) == pytest.approx(1)


def test_local_without_the_package_explains_the_fix(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    with pytest.raises(ProviderError, match="requirements-local.txt"):
        LocalEmbedder("m/x", 4).embed(["x"])


def test_local_dimension_mismatch_is_reported(monkeypatch):
    stub_sentence_transformers(monkeypatch, dim=8)
    with pytest.raises(ProviderError, match="8-dim"):
        LocalEmbedder("m/x", 4).embed(["x"])


# ---------- factories ----------

def test_embedder_factory(monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "none")
    assert get_embedder() is None
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "local")
    assert isinstance(get_embedder(), LocalEmbedder)
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "hf_api")
    e = get_embedder()
    assert isinstance(e, HFApiEmbedder) and settings.EMBEDDING_MODEL in e.url


def test_llm_factory(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    assert isinstance(get_llm(), OllamaProvider)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    llm = get_llm()
    assert isinstance(llm, GroqProvider) and llm.name.startswith("groq:")


def test_settings_reject_unknown_providers():
    from app.core.config import Settings
    with pytest.raises(ValueError):
        Settings(LLM_PROVIDER="openai")
    with pytest.raises(ValueError):
        Settings(EMBEDDING_PROVIDER="magic")


# ---------- LLM providers ----------

def gen(provider):
    return asyncio.run(provider.generate("sys", "hi"))


def test_ollama_request_and_response():
    seen = {}

    def handler(req):
        seen.update(url=str(req.url), body=json.loads(req.content))
        return httpx.Response(200, json={"message": {"content": "hello"}})

    p = OllamaProvider("http://o:11434/", "llama3.2", temperature=0.1, max_tokens=50,
                       transport=httpx.MockTransport(handler))
    assert gen(p) == "hello"
    assert seen["url"] == "http://o:11434/api/chat"
    assert seen["body"]["options"] == {"temperature": 0.1, "num_predict": 50} and seen["body"]["stream"] is False


def test_groq_request_and_response():
    seen = {}

    def handler(req):
        seen.update(auth=req.headers["authorization"], body=json.loads(req.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})

    p = GroqProvider("key", "llama-x", max_tokens=99, transport=httpx.MockTransport(handler))
    assert gen(p) == "hi" and seen["auth"] == "Bearer key"
    assert seen["body"]["max_tokens"] == 99 and seen["body"]["messages"][0]["role"] == "system"


@pytest.mark.parametrize("make", [
    lambda t: OllamaProvider("http://o", "m", transport=t),
    lambda t: GroqProvider("k", "m", transport=t),
])
@pytest.mark.parametrize("response", [
    httpx.Response(429, json={}), httpx.Response(500), httpx.Response(200, json={"unexpected": 1}),
    httpx.Response(200, text="<html>"),
])
def test_llm_failures_become_provider_errors(make, response):
    with pytest.raises(ProviderError):
        gen(make(httpx.MockTransport(lambda r: response)))


def test_groq_without_key_fails_before_any_request():
    p = GroqProvider("", "m", transport=httpx.MockTransport(lambda r: pytest.fail("called")))
    with pytest.raises(ProviderError, match="GROQ_API_KEY"):
        gen(p)


def test_groq_error_message_has_status_but_no_key():
    p = GroqProvider("sk-secret", "m", transport=httpx.MockTransport(lambda r: httpx.Response(429)))
    with pytest.raises(ProviderError) as e:
        gen(p)
    assert "429" in e.value.message and "sk-secret" not in e.value.message
