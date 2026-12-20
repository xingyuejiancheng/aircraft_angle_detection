"""Internal demo gates. Field acceptance limits have not been agreed."""

import math


def evaluate(rows, counts, duration, duplicates, orphans, tow_config=None):
    aligned = [r for r in rows if abs(r["dt_ms"]) <= 30]
    clear = [r for r in aligned if r["scenario"] == "clear"]
    errors = sorted(r["error"] for r in clear if r["error"] is not None)
    blocked = [r for r in aligned if r["scenario"] == "van_center"]
    all_errors = [r["error"] for r in aligned if r["error"] is not None]
    p95 = errors[math.ceil(len(errors) * 0.95) - 1] if errors else None
    checks = dict(
        coverage=len(clear) >= 100 and len(errors) >= 0.85 * len(clear),
        accuracy=p95 is not None and p95 <= 1.5 and max(all_errors) <= 1.5,
        time=duration >= 32 and len(rows) >= 298 and len(aligned) == len(rows),
        scenery=counts["overview"] >= 40 and counts["scene"] >= 60,
        variety=len({round(r["truth"]) for r in aligned}) >= 10,
        integrity=not duplicates and not orphans,
        evidence=bool(rows)
        and all(
            not r["missing"]
            and r["raw_state"] in (1, 2)
            and r["fused_state"] in (1, 2)
            and (
                r["fused"] is None
                or (r["raw"] is not None and abs(r["raw"] - r["fused"]) < 1e-5)
            )
            for r in rows
        ),
        obstruction=len(blocked) >= 4
        and all(
            r["fused_state"] == 2 and r["raw_state"] == 2 and not r["missing"]
            for r in blocked
        ),
        worker=sum(r["scenario"] == "worker" for r in aligned) >= 5,
    )
    if tow_config is not None:
        checks.pop("worker")
        checks["traffic"] = bool(rows) and all(r.get("traffic_clear") for r in rows)
        traffic = [r["traffic"] for r in rows if r.get("traffic")]
        checks["traffic_moves"] = bool(traffic) and all(
            max(p[i][0] for p in traffic) - min(p[i][0] for p in traffic) > 2.0
            for i in range(3)
        )
        if tow_config == "towbar":
            checks.pop("obstruction")
        else:
            for key in ("variety", "coverage", "accuracy"):
                checks.pop(key)
            checks["obstruction"] = len(rows) >= 298 and all(
                r["scenario"] == "capture_bay"
                and r["raw_state"] == 2
                and r["fused_state"] == 2
                and r.get("bulkhead_returns", 0) >= 100
                for r in rows
            )
    return dict(
        checks=checks,
        clear_p95_deg=p95,
        max_error_deg=max(all_errors, default=None),
        over_limit=sum(x > 1.5 for x in all_errors),
        passed=all(checks.values()),
        duplicates=duplicates,
        orphans=orphans,
        duration=duration,
    )
