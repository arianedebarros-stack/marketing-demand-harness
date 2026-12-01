"""T20 / AC02 — acurácia da classificação com o FakeLLMClient sobre frases rotuladas (D43)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from app.cli.eval_llm import (
    DEFAULT_DATASET,
    TARGET_ACCURACY,
    ClassificationCase,
    evaluate,
    format_report,
    load_cases,
)
from app.core.config import load_app_config
from app.llm.anthropic_client import LLMResponseError
from app.llm.base import InterpretationContext
from app.llm.fake_client import FakeLLMClient
from app.schemas.llm import Classification, ExtractedFields, LLMInterpretation

CONFIG = load_app_config()
TODAY = date(2026, 10, 19)  # segunda-feira
DATASET = Path(__file__).parent / "data" / "classification.jsonl"


def test_default_dataset_is_the_one_in_tests_data() -> None:
    assert DEFAULT_DATASET.resolve() == DATASET.resolve()


def test_dataset_has_at_least_20_labeled_phrases_with_known_types() -> None:
    cases = load_cases(DATASET)
    assert len(cases) >= 20
    assert len({case.id for case in cases}) == len(cases)
    assert all(case.type in CONFIG.task_types.types for case in cases)


def test_dataset_covers_every_type_the_fake_knows_and_two_it_does_not() -> None:
    labels = {case.type for case in load_cases(DATASET)}
    fake_types = {
        "Arte", "Social Media", "Vídeo", "Evento", "Material Impresso", "Banner Site",
        "Campanha", "Outro",
    }  # fmt: skip
    assert fake_types <= labels
    assert labels - fake_types == {"Push", "E-mail"}


def test_ac02_fake_classifies_at_least_90_percent() -> None:
    report = evaluate(FakeLLMClient(), load_cases(DATASET), config=CONFIG, today=TODAY)

    assert report.accuracy >= TARGET_ACCURACY
    assert report.passed
    # O Fake (§12) não tem palavra-chave para Push nem para E-mail: são os erros esperados.
    assert {result.case.id for result in report.misses} == {29, 30}


def test_hits_below_threshold_are_reported_apart() -> None:
    report = evaluate(FakeLLMClient(), load_cases(DATASET), config=CONFIG, today=TODAY)

    # Acertos que o harness não aceitaria sem confirmar o tipo: "Faz promoção da Krona."
    # (Arte 0,55) e os pedidos vagos (Outro 0,40).
    assert [result.case.id for result in report.low_confidence_hits] == [7, 26, 27, 28]
    assert report.threshold == CONFIG.task_types.classification_threshold


def test_format_report_lists_accuracy_misses_and_low_confidence() -> None:
    report = evaluate(FakeLLMClient(), load_cases(DATASET), config=CONFIG, today=TODAY)
    text = format_report(report)

    assert "Acurácia: 28/30 = 93,3% (meta 90%) → OK" in text
    assert "#29 esperado Push, veio Outro (0,40)" in text
    assert "#30 esperado E-mail, veio Outro (0,40)" in text
    assert "Acertos abaixo do limite de confiança (0,70): 4" in text
    assert "#7 Arte (0,55)" in text


class _FlakyClient:
    """Falha no texto marcado e devolve Arte 0,90 nos outros."""

    provider = "teste"

    def interpret(self, context: InterpretationContext) -> LLMInterpretation:
        if "falha" in context.messages[0]:
            raise LLMResponseError("resposta cortada por max_tokens")
        return LLMInterpretation(
            classification=Classification(type="Arte", confidence=0.9),
            extracted=ExtractedFields(),
            is_promotional=False,
        )


def test_client_error_counts_as_miss_and_evaluation_continues() -> None:
    cases = [
        ClassificationCase(id=1, text="arte com falha", type="Arte"),
        ClassificationCase(id=2, text="arte", type="Arte"),
    ]
    report = evaluate(_FlakyClient(), cases, config=CONFIG, today=TODAY)

    assert report.correct == 1
    assert report.accuracy == 0.5
    assert not report.passed
    assert report.misses[0].error == "LLMResponseError: resposta cortada por max_tokens"
    assert "#1 esperado Arte, erro: LLMResponseError" in format_report(report)
    assert "→ ABAIXO DA META" in format_report(report)


def test_each_case_is_interpreted_alone_with_empty_memory() -> None:
    seen: list[InterpretationContext] = []

    class Spy(_FlakyClient):
        def interpret(self, context: InterpretationContext) -> LLMInterpretation:
            seen.append(context)
            return super().interpret(context)

    cases = [ClassificationCase(id=i, text=f"pedido {i}", type="Arte") for i in (1, 2)]
    evaluate(Spy(), cases, config=CONFIG, today=TODAY)

    assert [c.messages for c in seen] == [["pedido 1"], ["pedido 2"]]
    assert all(c.known_fields == {} and c.asked_fields == [] for c in seen)
    assert all(c.today == TODAY for c in seen)


def _write(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "casos.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_load_cases_skips_blank_lines(tmp_path: Path) -> None:
    line = json.dumps({"id": 1, "text": "Arte da Ferjá", "type": "Arte"}, ensure_ascii=False)
    assert load_cases(_write(tmp_path, line, "", "  ")) == [
        ClassificationCase(id=1, text="Arte da Ferjá", type="Arte")
    ]


@pytest.mark.parametrize(
    "line",
    [
        "{não é json",
        '{"id": 1, "text": "Arte"}',
        '{"id": 1, "text": "Arte", "type": "Arte", "extra": true}',
        '{"id": 1, "text": "", "type": "Arte"}',
    ],
)
def test_load_cases_rejects_invalid_lines_with_line_number(tmp_path: Path, line: str) -> None:
    ok = '{"id": 1, "text": "Arte", "type": "Arte"}'
    with pytest.raises(ValueError, match=r"casos\.jsonl, linha 2"):
        load_cases(_write(tmp_path, ok, line))


def test_load_cases_rejects_duplicate_ids(tmp_path: Path) -> None:
    line = '{"id": 1, "text": "Arte", "type": "Arte"}'
    with pytest.raises(ValueError, match="linha 2: id 1 repetido"):
        load_cases(_write(tmp_path, line, line))


def test_unknown_label_is_rejected_by_evaluate() -> None:
    cases = [ClassificationCase(id=1, text="arte", type="Tipo Inexistente")]
    with pytest.raises(ValueError, match="#1: tipo 'Tipo Inexistente' não existe"):
        evaluate(FakeLLMClient(), cases, config=CONFIG, today=TODAY)
