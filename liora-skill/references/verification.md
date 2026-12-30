# Build and maintain checks

## Start with the user's observable result

Create the smallest independent witness of failure. Use the real entry point, including arguments, return status, emitted text, stored state and visible effects. Compare final values and types against an independent expectation. Run independent checks even after one has failed. Show each failed case and expected versus observed behavior, then return a failing status for the whole set. Where a later step depends on a failed prerequisite, explicitly mark that step untested. Use a known-good example and deliberately wrong variations in a temporary copy to verify the test can fail for the right reason. Include relevant negative cases, empty inputs and repeated actions.

For data that must survive a round trip, keep an independent copy of the expected values before calling the producer. Test equal items both adjacent and separated, plus distinct items sharing one field. Vary which side of a boundary the data falls on. Try a defect that removes only neighboring repetitions and one that changes the source as well as the output. Accept different legal encodings of the same data.

For a reusable verification skill, provide a clear trigger, prerequisites, one reproducible command, expected observations, failure interpretation and the limits of the claim. Resolve fixture paths from the caller's location. Use a fresh workspace, surface failures with a nonzero exit and avoid changing the original. Test from a second working directory. For maintenance, compare changed requirements with current behavior, fixtures, checks and documentation. Correct obsolete expectations separately from implementation defects. Never weaken a check only to get a pass.

## Model a tiny system

Distinguish permitted behavior from the implementation observed. List states, initial states, actions with actors, preconditions, transitions, and the property at risk. Include invalid attempts if those reveal a bug. A rule about who may cause a transition needs a check on the edge, even if the resulting state is otherwise legal.

For a bounded model, traverse reachable states in breadth-first order, preserving predecessors and checking every edge including edges to previously seen states. Report a shortest counterexample, the violated rule, and the number of states reached where available. Derive expected successors independently from the implementation. Check the full transition relation, including forbidden edges, self-loops and unknown states. Validate a changed model by reintroducing the original forbidden edge in a separate copy and proving the check catches it. Distinguish insufficient exploration from success. Compare the repair under identical assumptions and keep at least one positive path to guard against disabling all behavior. Label the boundary between a model and its deployed counterpart.

For a formal tool, inspect the exact input, configuration, exit status and diagnostic output. Keep the original trace. In a diagram, label actions in the user's terms, mark the bad edge, show relevant alternatives and distinguish reachable edges from unexamined ones. If the proof depends on a postulate or a bounded search, say so. Never present a sketch as tool output.

## Make a recurring error harder to repeat

Prefer removing a bad state or a redundant path to adding a reminder. When replacing a reminder with an executable rule, include runnable assertions for both passing and failing inputs. If needed, validate once at the input boundary, make the legal cases explicit and encode a focused check with an actionable error. In typed work, narrow unknown external data before use, separate same-shaped identifiers, forbid fields from incompatible variants, and require exhaustive handling. Compile valid examples and prove representative invalid calls fail for the intended reason. Also run runtime tests.

When replacing an internal interface, find aliases, indirect calls, tests and documentation. Move the consumers together, remove the obsolete entry when safe and search again. Check a representative downstream path. For public callers outside your control, preserve the promised compatibility window.

For independent concurrent output, choose separate ownership and names before locks. Publish completed results atomically, isolate retries, reconcile expected and observed identities and define a stable merge order. Test a partial run, retry, missing output and competing writes. Coordinate only the operation that truly needs one owner.

## Make false success visible

Test invalid inputs immediately beside valid ones. Vary the representation as well as the value. For structured data, exercise a malformed middle item followed by valid input, repeated identifiers separated by other records, preserved whitespace and immutable input. Check the exact first failure, absence of extra fields and unchanged source. Consider sparse sequences when positions matter.

For typed interfaces, exercise invalid assignments through named variables as well as literals. Where allowed, include compile-only negative tests whose success would itself fail compilation if the restriction disappeared. Keep the public module free of test side effects. Prove that adding an unhandled variant fails at the intended branch. Run a boundary value through the real parser as well.

In a state diagram, separate the edge that first violates the rule from a proposed guard change. Include return paths and permitted moves that the repair must preserve. Give the exact replay step in the user's environment and a count or trace that identifies success.

When the deliverable includes a graph or trace, generate the visible labels and edges from the traversed transitions. Compare the graph to an independent expected set and print differences in the reader's notation. For schema conversions, keep an example where an unwanted field survives every later step unless explicitly projected out. Check that the intended rejection occurred, so a crash for an unrelated reason cannot pass.
