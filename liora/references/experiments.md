# Compare alternatives and challenge assumptions

## Pick a winner without hiding tradeoffs

Write down the user's next action and the conditions every option must meet. Decide the comparison before looking at the winners. For a new interaction or unfamiliar design, try a few structurally different approaches with the same example and the same failure case. If only a written comparison is requested, dry-run the critical action. For an implementation, use the real consumer when possible.

If independent proposals are available, select the strongest complete base and explain the tradeoff. Borrow specific improvements only where they solve an observed problem. Record why incompatible suggestions were omitted. Recheck the combined output, including details every author may have assumed. An attractive version that fails a hard requirement still fails.

## Review a claim

Make the strongest plausible objection concrete. Identify the exact condition it needs, a minimal failing example, what an observer would see, and what would refute it. Reconcile conflicting reviews against actual behavior and the original requirement. A majority vote cannot settle a factual question.

Before editing, trace the affected path beyond the visible symptom. Check alternate callers, dependencies, saved data, recurring jobs, published material and failure recovery as applicable. Establish one invariant that would rule out the most expensive regression. Test it through an actual consumer or give a precise reason it remains unverified.

## Compare measurements

Require matched work, conditions, resource caps, error rates and output quality. Establish a useful baseline. Distinguish warm-up from measured work. Count failures, retries and missing results. For timed work, set one timeout policy before the trial. Report completions per attempt alongside latency for completions. Excluding slower failures can reverse a ranking. Check whether a bottleneck moved or work was skipped. Report the sample size, units, typical case and spread. Calculate ratios in the requested direction. Avoid averaging unequal group rates. Check the instrument itself. A saturated load generator, slow capture device or shared queue can conceal the true bottleneck. Increase the instrument's capacity alone and repeat the same workload. If the result moves, distinguish that limit from the behavior being measured. If work differs, reject the claimed comparison and name the smallest fair rerun.

## When repeated attempts fail

Find the premise the attempts share. State the prediction it makes and a different prediction under a rival explanation. Choose one cheap observation that separates them before another change. If the premise is wrong, simplify the design around the corrected fact and remove obsolete workarounds. Preserve working behavior with a regression check.

## Make the comparison diagnostic

For a design choice, walk the same successful attempt and the same plausible mistake from start to finish. Count backtracking and confirmation in each. Check the most crowded state including navigation. Tell the reader what new fact would change the recommendation.

For a factual dispute, connect each claim to its own concrete observation. Include the unaffected control. Check any proposed explanation in both directions. Seeing a trait in every failed case leaves open whether successful cases share it. When possible, change only this trait and predict results in both directions. Keep decisions about intended policy separate from findings about actual behavior.

In a proposed interface, count failed-path actions from the same starting state as the successful path and include how a user backs out. A faster-looking design may have a worse recovery path. Avoid destructive first taps. If a correction can preserve part of a prior choice, show exactly what the user can keep.
