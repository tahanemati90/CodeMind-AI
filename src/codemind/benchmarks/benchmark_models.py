import json
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    case_id: str
    source_code: str
    expected_codes: list[str] = field(default_factory=list)
    category: str = "general"
    description: str = ""


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    total_samples: int
    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int = 0
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    accuracy: float = 0.0
    per_rule_stats: dict[str, dict[str, Any]] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)

    def to_markdown(self) -> str:
        lines = [
            "# CodeMind AI Benchmark Report",
            f"- Total Samples: {self.total_samples}",
            f"- True Positives (TP): {self.true_positives}",
            f"- True Negatives (TN): {self.true_negatives}",
            f"- False Positives (FP): {self.false_positives}",
            f"- False Negatives (FN): {self.false_negatives}",
            f"- Accuracy: {self.accuracy * 100:.1f}%",
            f"- Precision: {self.precision:.2f}",
            f"- Recall: {self.recall:.2f}",
            f"- F1 Score: {self.f1_score:.2f}",
        ]
        if self.per_rule_stats:
            lines.append("\n## Per-Rule Breakdown")
            lines.append("| Rule | TP | FP | FN | Precision | Recall | F1 |")
            lines.append("| :--- | :--: | :--: | :--: | :--: | :--: | :--: |")
            for rule, s in sorted(self.per_rule_stats.items()):
                lines.append(
                    f"| {rule} | {s['tp']} | {s['fp']} | {s['fn']} | {s['precision']:.2f} | {s['recall']:.2f} | {s['f1']:.2f} |"
                )
        return "\n".join(lines) + "\n"
