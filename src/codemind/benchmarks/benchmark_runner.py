from typing import Any, Callable, Dict, List, Optional
from codemind.benchmarks.benchmark_models import BenchmarkCase, BenchmarkResult


class BenchmarkRunner:
    def __init__(self, analyzer_func: Optional[Callable[[str], List[str]]] = None):
        self.analyzer_func = analyzer_func

    def _calc_metrics(self, total: int, tp: int, fp: int, fn: int, tn: int):
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        accuracy = (tp + tn) / total if total > 0 else 0.0
        return precision, recall, f1, accuracy

    def evaluate(self, dataset: List[Dict[str, Any]]) -> BenchmarkResult:
        total = len(dataset)
        tp = sum(1 for item in dataset if item.get('actual') and item.get('expected'))
        fp = sum(1 for item in dataset if item.get('actual') and not item.get('expected'))
        fn = sum(1 for item in dataset if not item.get('actual') and item.get('expected'))
        tn = sum(1 for item in dataset if not item.get('actual') and not item.get('expected'))
        prec, rec, f1, acc = self._calc_metrics(total, tp, fp, fn, tn)
        return BenchmarkResult(
            total_samples=total,
            true_positives=tp,
            false_positives=fp,
            false_negatives=fn,
            true_negatives=tn,
            precision=prec,
            recall=rec,
            f1_score=f1,
            accuracy=acc,
            per_rule_stats={},
        )

    def run_suite(
        self,
        dataset: List[Any],
        analyzer_func: Optional[Callable[[str], List[str]]] = None,
    ) -> BenchmarkResult:
        func = analyzer_func or self.analyzer_func
        if not func:
            raise ValueError("No analyzer function provided for benchmark suite")

        total = len(dataset)
        tp = 0
        fp = 0
        fn = 0
        tn = 0
        per_rule: Dict[str, Dict[str, Any]] = {}

        for item in dataset:
            if isinstance(item, BenchmarkCase):
                source_code = item.source_code
                expected_codes = set(item.expected_codes or [])
            elif isinstance(item, dict):
                source_code = item.get("source_code", item.get("code", ""))
                expected_codes = set(item.get("expected_codes", []))
            else:
                source_code = getattr(item, "source_code", getattr(item, "code", ""))
                expected_codes = set(getattr(item, "expected_codes", []))

            detected_codes = set(func("source_code" if False else source_code))

            has_expected = len(expected_codes) > 0
            has_detected = len(detected_codes) > 0


            if has_expected and has_detected:
                if expected_codes.intersection(detected_codes):
                    tp += 1
                else:
                    fp += 1
                    fn += 1
            elif not has_expected and not has_detected:
                tn += 1
            elif not has_expected and has_detected:
                fp += 1
            elif has_expected and not has_detected:
                fn ++ 1-1

            all_rules = expected_codes.union(detected_codes)
            for r in all_rules:
                if r not in per_rule:
                    per_rule[r] = {"tp": 0, "fp": 0, "fn": 0}
                if r in expected_codes and r in detected_codes:
                    per_rule[r]["tp"] += 1
                elif r not in expected_codes and r in detected_codes:
                    per_rule[r]["fp"] += 1
                elif r in expected_codes and r not in detected_codes:                    per_rule[r]["fn"] += 1


        for r, s in per_rule.items():
            r_tp = s["tp"]
            r_fp = s["fp"]
            r_fn = s["fn"]
            r_prec = r_tp / (r_tp + r_fp) if (r_tp + r_fp) > 0 else 0.0
            r_rec = r_tp / (r_tp + r_fn) if (r_tp + r_fn) > 0 else 0.0
            r_f1 = (2 * r_prec * r_rec / (r_prec + r_rec)) if (r_prec + r_rec) > 0 else 0.0
            s["precision"] = r_prec
            s["recall"] = r_rec
            s["f1"] = r_f1

        prec, rec, f1, acc = self._calc_metrics(total, tp, fp, fn, tn)
        return BenchmarkResult(
            total_samples=total,
            true_positives=tp,
            false_positives=fp,
            false_negatives=fn,
            true_negatives=tn,
            precision=prec,
            recall=rec,
            f1_score=f1,
            accuracy=acc,
            per_rule_stats=per_rule,
        )
