# Numbers, records and experiments

## Start with one row

Identify the unit of observation and the question. Inspect real fields, encodings and example rows. Preserve identifiers, including leading zeros. Distinguish a missing value, a recorded zero, an invalid row and a record outside the requested period.

- Define the key and the rule for duplicates, corrections, ties and cancellations. An update may describe a new state or an additional event. Decide which before summing.
- Put filtering, version selection and aggregation in the order required by the question. "Latest state as of Friday" excludes later changes before resolving the latest record. "Current state of Friday's orders" may include them.
- Check join cardinality. Count unique keys before and after. Reconcile included, excluded and unresolved records with the input. Document material assumptions and isolate ambiguity rather than silently dropping it.

## Compute and challenge

Use exact units for money. Retain precision until the specified rounding step. Check the denominator, handling of zero, time window and whether a change is relative or in percentage points. Calculate a combined rate from counts. To pool means, multiply each mean by its group size, add those products and divide by the total size. Check the result lies between the group means. If weights are unknown, give a formula or bounds. Compare subgroup and overall results before drawing conclusions.

If records are incomplete, bound the answer under both favorable and unfavorable outcomes before assuming a typical value. Keep shared constraints intact. After a revision, show whether any remaining uncertainty can change the decision. Put the before and after totals beside their units and scope.

Recompute a result a different way. Try an empty group, a refund at the boundary, or an extreme value. With a spreadsheet, check relative and fixed references by filling a second row. Distinguish underlying values, formulas and displayed rounding. Use a recalculating reader before claiming a workbook recalculates.

## Measure an effect

Define the comparison, sample, metric and failure condition before inspecting outcomes. Match inputs, versions, workload, warm-up and limits. Verify the useful work happened. Include failures and variability. Report paired differences and sample size. Distinguish a faster successful run from skipped work, lower quality or changed conditions. Do not generalize one small trial or infer causation from an association.

## Reconcile two lists

When each row represents one item, compare actual keys and their frequencies. Separate absent keys, new keys, repeated keys, changes to tracked fields and ambiguous matches. Keep duplicate records out of one-to-one comparisons until the conflict is resolved. Verify that every row in each input has been accounted for. Show whether several reported ranges can hold at the same time.
