"""Bind trusted host readers to a local evidence plan. Nothing runs on import."""
from concurrent.futures import ThreadPoolExecutor
import json

if __package__:
    from . import workflow, reconcile
else:
    import workflow
    import reconcile


def collect(question, sources, readers, required, *, host="generic", parallel=False,
            min_origins=1):
    """Use one host callback per readable source. Return a plan, gaps and evidence.

    sources contains (kind, opaque handle) pairs in order. readers maps each kind
    to an authorized callable (question, source_id, handle, keys) -> review dict.
    Each reader should locate every required key. min_origins counts distinct
    declared originals across the accepted notes for each fact.
    The host controls access, cancellation and time limits for each callback.
    """
    reconcile.check_minimum(min_origins)
    inputs, keys = list(sources), tuple(required)
    if not inputs or not keys or isinstance(required, str):
        raise ValueError("Supply sources and a list of required fact keys")
    for key in keys:
        reconcile.label(key)
    caps = {k for k, reader in readers.items() if k in reconcile.KINDS and callable(reader)}
    plan = workflow.plan(question, host, kinds=[k for k, _ in inputs],
                         caps=caps | ({"delegate"} if parallel else set()))
    tasks = []
    gaps = {}
    approved = {row["input"] for row in plan["observations"] if row.get("tool")}
    for item, (kind, handle) in zip(plan["inputs"], inputs):
        sid = item["id"]
        if kind in caps and handle is not None and sid not in approved:
            gaps[sid] = "Source omitted by the review plan."
        elif kind in caps and handle is not None:
            tasks.append((sid, kind, handle))
        else:
            gaps[sid] = "Missing input or authorized reader."

    def run(task):
        sid, kind, handle = task
        try:
            note = readers[kind](question, sid, handle, keys)
            payload = json.dumps(note, allow_nan=False)
            sources, groups = reconcile.parse_parts([(sid, payload)])
            if (len(note["sources"]) != 1 or list(sources) != [sid]
                    or sources[sid]["kind"] != kind or not note["claims"]
                    or any(c.get("source") != sid for rows in groups.values() for c in rows)):
                return sid, None, "Missing or misattributed observations."
            # Check each note before merging. Actual copy chains need all sources.
            seen = set()
            for key, rows in groups.items():
                fact, _ = reconcile.assess(rows, sources, {sid: sid})
                if fact["observed_origins"]:
                    seen.add(key)
            missing = sorted(set(keys) - seen)
            gap = "Missing located observations: " + ", ".join(missing) if missing else None
            return sid, (sources[sid], groups), gap
        except Exception as exc:
            return sid, None, "Reader failed (" + type(exc).__name__ + ")."

    concurrent = parallel and len(tasks) > 1 and plan["execution"]["mode"] == "parallel"
    if concurrent:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(run, tasks))
    else:
        results = list(map(run, tasks))
    groups = {key: [] for key in keys}
    accepted = {sid: data[0] for sid, data, _ in results if data}
    roots = reconcile.origins(accepted, strict=False)
    for sid, data, error in results:
        if error:
            gaps[sid] = error
        if not data:
            continue
        if roots[sid] is None:
            gaps[sid] = "Unknown or cyclic original source."
            del accepted[sid]
            continue
        for key, rows in data[1].items():
            groups.setdefault(key, []).extend(rows)
    evidence = reconcile.report(accepted, groups, roots, min_origins)
    return {"mode": "parallel" if concurrent else "sequential", "plan": plan,
            "gaps": gaps, "evidence": evidence,
            "evidence_complete": not gaps and evidence["status"] == "supported" and plan["status"] == "ready"}
