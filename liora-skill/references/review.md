# Continue a task and check the result

Run helpers from the skill folder. Keep logs local and supply only authorized paths. Without a shell, apply the same checks by hand.

## Resume

Pipe an ordered JSON list into python3 scripts/session.py. Save the list with the task and append turns to resume. A second set with a different value blocks that key. Use replace for an explicit correction and resolve to choose a disputed value. Restore uses a zero-based checkpoint where zero is the empty state. Restoring also restores assignments. A handoff records an owner and sends nothing.

~~~json
[{"op":"set","key":"length","value":80},{"op":"set","key":"length","value":60},{"op":"resolve","key":"length","value":60},{"op":"replace","key":"length","value":40},{"op":"handoff","output":"note","owner":"editor"}]
~~~

Pass the active limits and open conflicts to the next reviewer. Recheck every affected output. Keep unrelated work intact.

## Plan

Use [workflow](workflow.md) for host capabilities and missing files. The stages list orders explicit work, generally evidence and calculations before writing, export and checks. The after field contains prerequisite step numbers. A margin below half a model score unit (64 integer ticks) triggers review. It is a heuristic. Check the intended order yourself, especially with nested exclusions.

## Audit

Pipe a JSON object into python3 scripts/audit.py. Inspect each section individually. No files checked means delivery has not been established.

~~~json
{"reply":"Join us on May 9.\nRoom B has 36 seats.","lines":2,"include":["Room B","36"],"avoid":["18:30"],"facts":[{"name":"date","sources":[{"source":"poster","locator":"heading","value":"9 May"}]}],"files":[{"path":"../examples/poster.pdf","format":"pdf"}]}
~~~

Supply one field per fact. For other fields include a claim string copied from the reply. Dates compare one English month and day only. Years, negations, numerical dates, alternative events, unit equivalence and context require manual review. A match compares supplied observations without authenticating them. Inspect the original at the locator. Use [reconciliation](reconcile.md) to track shared sources. Reopen exports with a reader, watch or listen through the end, and verify usability. Only use trusted files with external probes.

## Compare multiple records

From the skill folder run the following command with the full kit. The example compares a PDF reading with a table and a note.

~~~sh
python3 scripts/crosscheck.py < ../examples/observations.json
~~~

Each required source ID needs an observation, a nonempty locator and a value. Use a full ISO date or an English month followed by a day and year. Use integers for counts. Supported units include kg, g, km, m, cm, mm, min, s and ms. Comparisons use exact conversions. Report inconsistent dimensions or ambiguous formats for review. Agreement only describes those observations. Inspect originals, shared origins, dates, uncertainty and authority before relying on a result. The helper reads supplied observations and does not extract claims from arbitrary media.

A repeated constraint cannot settle an open disagreement automatically. To explicitly lift a constraint append an event such as {"op":"withdraw","key":"length"}. For multi-output plans a null guide marks an unresolved action to check. Keep the requested output even if routing is uncertain. Text checks can flag some negations for review. Always check meaning in context.
