# Engineering and automation

## Diagnose

Reproduce the user's observable failure on a safe input. Trace one example from entry to result, recording where expected and observed values first diverge. Read the relevant callers, contract, configuration and existing tests. State two plausible causes and run the smallest experiment for which their predictions differ. After two unsuccessful fixes with the same premise, test the premise directly.

## Design the smallest durable change

Identify valid states and transitions, units, ownership, ordering and failure behavior. Preserve public contracts and unrelated work. Represent invalid combinations explicitly at the input boundary. Where a change spans modules, sketch the input and output of each before editing. Map old and new callers, stored data, compatibility needs and rollback.

For repeated or interrupted work, define the identity of one operation. Test retries before and after a partial write. Keep independent outputs separate and coordinate shared updates at the owner. Check which effects survive cancellation or a crash. At a handoff between a record and an external action, name the event that authorizes the action. Confirm durable success before releasing an item or claiming completion. On an unknown outcome, look up the operation by its stable identity before retrying. Keep a failed handoff visible for reconciliation. Avoid silently swallowing unexpected failures.

## Verify and review

1. Capture the failure in a minimal behavioral test. Confirm it distinguishes the original from the intended behavior.
2. Run the repaired case, an ordinary case, a boundary and a neighboring caller. Consider one-shot inputs, empty data, precision, simultaneous writers or cancellation when relevant.
3. Use an independent reference for tricky logic. Enumerate small cases or check a property such as conserved totals, stable order or unchanged results on a retry.
4. Check the tests themselves. Choose a plausible wrong behavior that would still pass the obvious example. Predict the failure and confirm that a test catches it on a safe temporary copy when feasible. Avoid changing the real implementation for this experiment.
5. Exercise the real entry point. Inspect generated output and the final change set. Distinguish checks run, checks skipped and residual uncertainty.

For incremental inputs, change the grouping while keeping the data identical. Check the moment output becomes available, the result at exhaustion and the handling of unusual but valid values. Keep useful regression tests with the fix when requested. Include small independent reference checks where they catch cases that handpicked examples miss.

For review, lead with concrete user impact and the smallest reproducer. Tie each finding to a location, mechanism and verification. Rank by impact and likelihood. Omit speculative style complaints. For a performance claim, compare matched workloads and verify output equivalence before timing.

## Prove that the contract survives

When changing a shared operation, list distinct caller behaviors. For each, compare the old and proposed result to an independent expectation. Preserve the smallest failing input as an assertion on the corrected path. Test one less obvious neighbor such as an explicit empty value, a tie, whitespace, the first item of a one-shot input or an interrupted retry.

While simplifying, test the original contract first, remove redundant logic with behavior unchanged, then add the requested behavior at a single decision point. Show a test that distinguishes each step. When practical, compare the old and new implementations across the boundary where a calculation changes. Use exact arithmetic for discrete values. Include a second call with a different input to expose leaked state.

When migrating, verify all public entry points and the absence of deprecated names. For ordered data, assert exact contents and order on empty, multiple and repeated inputs. Running a function without checking its result is insufficient.

### Choose a test that could change the decision

- Check each consumer's own view on the full set of relevant cases. Equal lengths can hide a change of contents or order. Track old, proposed and required behavior side by side. Express both what should change and what must stay identical in executable assertions.
- Where callers choose incompatible representations, move the conversion behind one boundary. Use a distinct parameter name, keyword-only argument or typed value to expose stale calls if the contract allows it. Test each known wrong path separately. Assert its exact wrong field, value or exception and confirm a valid round trip at the boundary.
- When reducing code, keep the new public function small. Put a compact equivalence check around the removed logic using exact values on either side of a meaningful discontinuity. Show why a tempting simplification would disagree. A behavioral test should still pass after redundant layers disappear.

### Make ordering tests distinguish real alternatives

For an order-sensitive transformation, construct a sequence whose first appearances differ both from sorted order and from the order of last updates. Preserve a surviving extra field in the test input to expose accidental leakage. Check exact output keys. A correct test should fail if someone adds sorting or moves an updated item to the end. For a type restriction, isolate each prohibited substitution in its own negative test so a second error cannot hide the first. Keep type-only checks out of normal execution.
