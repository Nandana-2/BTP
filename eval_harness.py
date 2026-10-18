"""Calibration metrics: per-category accuracy, confusion matrix, threshold routing."""
import time
from collections import Counter, defaultdict
from models import BugLocation

THRESHOLDS = [round(0.5 + 0.05 * i, 2) for i in range(10)]  # 0.50 .. 0.95
LABELS = [b.value for b in BugLocation]


def run(agent, cases, repeats=1, sleep=0.0):
    """Run every case `repeats` times. Returns a flat list of (case, result) pairs."""
    pairs = []
    for c in cases:
        for _ in range(repeats):
            pairs.append((c, agent.triage(c)))
            if sleep:
                time.sleep(sleep)
    return pairs


def consistency(pairs):
    """Per case: how often the runs agree, and how much confidence varies."""
    by_case = defaultdict(list)
    for c, r in pairs:
        by_case[c.case_id].append((c, r))
    out = {}
    for cid, runs in by_case.items():
        preds = [r.predicted_location.value for _, r in runs]
        confs = [r.confidence for _, r in runs]
        modal, count = Counter(preds).most_common(1)[0]
        out[cid] = {
            "truth": runs[0][0].ground_truth.value,
            "runs": len(runs),
            "predictions": dict(Counter(preds)),
            "modal_prediction": modal,
            "agreement": count / len(runs),
            "conf_min": min(confs), "conf_max": max(confs),
            "conf_mean": sum(confs) / len(confs),
        }
    return out


def per_category_accuracy(pairs):
    tot, ok = Counter(), Counter()
    for c, r in pairs:
        g = c.ground_truth.value
        tot[g] += 1
        ok[g] += r.predicted_location == c.ground_truth
    return {g: {"correct": ok[g], "total": tot[g], "accuracy": ok[g] / tot[g]} for g in tot}


def confusion_matrix(pairs):
    m = defaultdict(Counter)
    for c, r in pairs:
        m[c.ground_truth.value][r.predicted_location.value] += 1
    return {g: dict(m[g]) for g in m}


def threshold_sweep(pairs, thresholds=THRESHOLDS):
    rows = []
    n = len(pairs)
    for t in thresholds:
        auto = [(c, r) for c, r in pairs if r.confidence >= t]
        esc = [(c, r) for c, r in pairs if r.confidence < t]
        auto_acc = (sum(r.predicted_location == c.ground_truth for c, r in auto) / len(auto)
                    if auto else None)
        rows.append({
            "threshold": t,
            "auto_fraction": len(auto) / n if n else 0,
            "auto_accuracy": auto_acc,
            "escalated_fraction": len(esc) / n if n else 0,
            "escalated_by_true_category": dict(Counter(c.ground_truth.value for c, _ in esc)),
        })
    return rows


def format_report(pairs):
    out = ["\n=== Per-case results ==="]
    for c, r in pairs:
        mark = "OK " if r.predicted_location == c.ground_truth else "ERR"
        out.append(f"[{mark}] {c.case_id:28s} truth={c.ground_truth.value:20s} "
                   f"pred={r.predicted_location.value:20s} conf={r.confidence:.2f}")
        if r.question:
            out.append(f"       Q: {r.question}")
    cons = consistency(pairs)
    if any(v["runs"] > 1 for v in cons.values()):
        out.append("\n=== Run-to-run consistency ===")
        for cid, v in cons.items():
            out.append(f"{cid:28s} truth={v['truth']:20s} agree={v['agreement']:.0%} "
                       f"conf {v['conf_min']:.2f}-{v['conf_max']:.2f}  {v['predictions']}")
    out.append("\n=== Per-category accuracy (over all runs) ===")
    for g, s in per_category_accuracy(pairs).items():
        out.append(f"{g:22s} {s['correct']}/{s['total']}  ({s['accuracy']:.0%})")
    out.append("\n=== Confusion matrix (rows=truth, cols=predicted) ===")
    cm = confusion_matrix(pairs)
    out.append(f"{'':22s}" + "".join(f"{l[:10]:>12s}" for l in LABELS))
    for g in LABELS:
        if g in cm:
            out.append(f"{g:22s}" + "".join(f"{cm[g].get(l, 0):>12d}" for l in LABELS))
    out.append("\n=== Confidence-threshold sweep ===")
    out.append(f"{'thr':>5s} {'auto%':>7s} {'auto acc':>9s} {'esc%':>7s}  escalated (true categories)")
    for r in threshold_sweep(pairs):
        acc = "n/a" if r["auto_accuracy"] is None else f"{r['auto_accuracy']:.0%}"
        out.append(f"{r['threshold']:>5.2f} {r['auto_fraction']:>7.0%} {acc:>9s} "
                   f"{r['escalated_fraction']:>7.0%}  {r['escalated_by_true_category']}")
    return "\n".join(out)


def to_json(pairs):
    return {
        "cases": [{"case": c.to_dict(), "result": r.to_dict()} for c, r in pairs],
        "consistency": consistency(pairs),
        "per_category_accuracy": per_category_accuracy(pairs),
        "confusion_matrix": confusion_matrix(pairs),
        "threshold_sweep": threshold_sweep(pairs),
    }
