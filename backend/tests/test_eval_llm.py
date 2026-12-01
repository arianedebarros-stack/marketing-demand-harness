"""T20 — ``make eval-llm`` testado com o SDK simulado: nunca chama a API real (D43)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest

from app.cli import eval_llm
from app.core.config import ConfigError, Settings
from app.llm.anthropic_client import AnthropicClient
from tests.test_anthropic_client import CASE_02_TOOL_INPUT, FakeSDK, _response, _tool_use


def _settings() -> Settings:
    return Settings.model_validate({"anthropic_api_key": "sk-ant-nao-imprimir"})


def _answer(type_name: str, confidence: float) -> Any:
    classification = {"type": type_name, "confidence": confidence}
    payload = {**CASE_02_TOOL_INPUT, "classification": classification}
    return _response(_tool_use(payload))


def _client(*responses: Any) -> AnthropicClient:
    return AnthropicClient(model="claude-opus-5-5", sdk=FakeSDK(*responses))


def _dataset(tmp_path: Path) -> Path:
    path = tmp_path / "casos.jsonl"
    path.write_text(
        '{"id": 1, "text": "Faz uma arte da Ferjá", "type": "Arte"}\n'
        '{"id": 2, "text": "Manda um push no app", "type": "Push"}\n',
        encoding="utf-8",
    )
    return path


def test_run_reports_accuracy_and_returns_0_when_target_is_met(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    client = _client(_answer("Arte", 0.95), _answer("Push", 0.88))

    code = eval_llm.run(settings=_settings(), client=client, dataset=_dataset(tmp_path))

    out = capsys.readouterr().out
    assert code == 0
    assert "Modelo: claude-opus-5-5 | esforço: medium | casos: 2" in out
    assert "Acurácia: 2/2 = 100,0% (meta 90%) → OK" in out
    assert "sk-ant-nao-imprimir" not in out


def test_run_returns_1_below_target(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    client = _client(_answer("Arte", 0.95), _answer("Outro", 0.5))

    code = eval_llm.run(settings=_settings(), client=client, dataset=_dataset(tmp_path))

    out = capsys.readouterr().out
    assert code == 1
    assert "Acurácia: 1/2 = 50,0% (meta 90%) → ABAIXO DA META" in out
    assert "#2 esperado Push, veio Outro (0,50)" in out


def _status_error(cls: type[anthropic.APIStatusError], status: int) -> anthropic.APIStatusError:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("erro", response=httpx2.Response(status, request=request), body=None)


def test_api_error_on_one_case_counts_as_miss(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    client = _client(_status_error(anthropic.InternalServerError, 529), _answer("Push", 0.9))

    code = eval_llm.run(settings=_settings(), client=client, dataset=_dataset(tmp_path))

    out = capsys.readouterr().out
    assert code == 1
    assert "#1 esperado Arte, erro: InternalServerError" in out


def test_authentication_error_stops_the_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    client = _client(_status_error(anthropic.AuthenticationError, 401))

    code = eval_llm.run(settings=_settings(), client=client, dataset=_dataset(tmp_path))

    out = capsys.readouterr().out
    assert code == 1
    assert "Confira ANTHROPIC_API_KEY" in out
    assert "Acurácia" not in out


def test_invalid_dataset_is_reported(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "ruim.jsonl"
    path.write_text("{não é json\n", encoding="utf-8")

    assert eval_llm.run(settings=_settings(), client=_client(), dataset=path) == 1
    assert "ERRO no dataset: " in capsys.readouterr().out


def test_main_uses_default_dataset_or_argument(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Path] = []

    def fake_run(*, settings: Settings, client: Any = None, dataset: Path) -> int:
        seen.append(dataset)
        return 0

    monkeypatch.setattr(eval_llm, "run", fake_run)

    assert eval_llm.main([]) == 0
    assert eval_llm.main(["outro.jsonl"]) == 0
    assert seen == [eval_llm.DEFAULT_DATASET, Path("outro.jsonl")]


def test_main_reports_config_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken() -> Settings:
        raise ConfigError(".env: configuração inválida")

    monkeypatch.setattr(Settings, "load", staticmethod(broken))

    assert eval_llm.main([]) == 1
    assert "configuração inválida" in capsys.readouterr().out
