"""Avaliação da classificação (T20, AC02, D43): ``make eval-llm`` ou ``make eval-llm DATASET=...``.

Interpreta cada frase rotulada de ``tests/data/classification.jsonl`` sozinha (sem memória) e
compara o tipo devolvido com o rótulo. Acerto = tipo igual ao rótulo, com qualquer confiança; os
acertos abaixo de ``classification_threshold`` aparecem à parte, porque o harness pediria
confirmação do tipo. ``make eval-llm`` usa o LLM real (sem fallback), uma chamada por frase; o
teste ``test_classification.py`` usa as mesmas funções com o FakeLLMClient.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import anthropic
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.config import AppConfig, ConfigError, Settings, load_app_config
from app.llm.anthropic_client import AnthropicClient, LLMResponseError
from app.llm.base import InterpretationContext, LLMClient

# Critério de aceite AC02 da SPEC (§16), não regra de negócio.
TARGET_ACCURACY = 0.90
DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "tests" / "data" / "classification.jsonl"


class ClassificationCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: int
    text: str = Field(min_length=1)
    type: str = Field(min_length=1)


@dataclass(frozen=True)
class CaseResult:
    case: ClassificationCase
    predicted: str | None = None
    confidence: float | None = None
    error: str | None = None

    @property
    def correct(self) -> bool:
        return self.error is None and self.predicted == self.case.type


@dataclass(frozen=True)
class EvalReport:
    results: list[CaseResult]
    threshold: float
    target: float = TARGET_ACCURACY

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def correct(self) -> int:
        return sum(result.correct for result in self.results)

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    @property
    def passed(self) -> bool:
        return self.total > 0 and self.accuracy >= self.target

    @property
    def misses(self) -> list[CaseResult]:
        return [result for result in self.results if not result.correct]

    @property
    def low_confidence_hits(self) -> list[CaseResult]:
        return [
            result
            for result in self.results
            if result.correct and (result.confidence or 0.0) < self.threshold
        ]


def load_cases(path: Path) -> list[ClassificationCase]:
    """Lê o JSONL (uma frase por linha; linhas em branco são ignoradas)."""
    cases: list[ClassificationCase] = []
    seen: set[int] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        where = f"{path.name}, linha {number}"
        try:
            case = ClassificationCase.model_validate(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{where}: JSON inválido ({exc.msg})") from exc
        except ValidationError as exc:
            problems = "; ".join(
                f"{'.'.join(str(p) for p in err['loc']) or 'linha'}: {err['msg']}"
                for err in exc.errors()
            )
            raise ValueError(f"{where}: {problems}") from exc
        if case.id in seen:
            raise ValueError(f"{where}: id {case.id} repetido")
        seen.add(case.id)
        cases.append(case)
    return cases


def evaluate(
    client: LLMClient,
    cases: Sequence[ClassificationCase],
    *,
    config: AppConfig,
    today: date,
) -> EvalReport:
    """Interpreta cada caso sozinho. Erro do LLM conta como erro de classificação, exceto
    credencial recusada, que interrompe a avaliação."""
    for case in cases:
        if case.type not in config.task_types.types:
            raise ValueError(f"#{case.id}: tipo {case.type!r} não existe em task_types.json")

    results: list[CaseResult] = []
    for case in cases:
        context = InterpretationContext.build(
            config, today=today, messages=[case.text], known_fields={}, asked_fields=[]
        )
        try:
            classification = client.interpret(context).classification
        except anthropic.AuthenticationError:
            raise
        except (anthropic.APIError, LLMResponseError) as exc:
            results.append(CaseResult(case=case, error=f"{type(exc).__name__}: {exc}"))
            continue
        results.append(
            CaseResult(
                case=case, predicted=classification.type, confidence=classification.confidence
            )
        )
    return EvalReport(results=results, threshold=config.task_types.classification_threshold)


def _num(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def _percent(value: float) -> str:
    return _num(value * 100, 1).removesuffix(",0") + "%"


def format_report(report: EvalReport) -> str:
    status = "OK" if report.passed else "ABAIXO DA META"
    lines = [
        f"Acurácia: {report.correct}/{report.total} = {_num(report.accuracy * 100, 1)}% "
        f"(meta {_percent(report.target)}) → {status}",
        "",
        f"Erros: {len(report.misses)}",
    ]
    for result in report.misses:
        expected = f"  #{result.case.id} esperado {result.case.type}, "
        if result.error is not None:
            lines.append(f"{expected}erro: {result.error}")
        else:
            lines.append(f"{expected}veio {result.predicted} ({_num(result.confidence or 0.0)})")
        lines.append(f"      {result.case.text}")
    lines += [
        "",
        f"Acertos abaixo do limite de confiança ({_num(report.threshold)}): "
        f"{len(report.low_confidence_hits)}",
    ]
    for result in report.low_confidence_hits:
        lines.append(f"  #{result.case.id} {result.predicted} ({_num(result.confidence or 0.0)})")
        lines.append(f"      {result.case.text}")
    return "\n".join(lines)


def run(
    *, settings: Settings, client: AnthropicClient | None = None, dataset: Path = DEFAULT_DATASET
) -> int:
    try:
        cases = load_cases(dataset)
    except (OSError, ValueError) as exc:
        print(f"ERRO no dataset: {exc}")
        return 1
    config = load_app_config(settings.config_dir)
    llm = client or AnthropicClient.from_settings(settings)
    today = datetime.now(settings.timezone).date()
    print(f"Modelo: {llm.model} | esforço: {llm.effort} | casos: {len(cases)}")
    print(f"Dataset: {dataset}\n")
    try:
        report = evaluate(llm, cases, config=config, today=today)
    except anthropic.AuthenticationError:
        print("ERRO: a API recusou a credencial. Confira ANTHROPIC_API_KEY no .env.")
        return 1
    except ValueError as exc:
        print(f"ERRO no dataset: {exc}")
        return 1
    print(format_report(report))
    return 0 if report.passed else 1


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    dataset = Path(args[0]) if args else DEFAULT_DATASET
    try:
        settings = Settings.load()
    except ConfigError as exc:
        print(f"ERRO de configuração:\n{exc}")
        return 1
    return run(settings=settings, dataset=dataset)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
