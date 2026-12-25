# Mathematics

Decide what is being asked before working: a contest answer, a proof, a check of someone else's proof, a computation, or whether something is already known. Use the available proof or contest specialist for the work itself. This guide covers what to verify and how to report it.

## Label every claim

| Label | Requires |
| --- | --- |
| Proved here | Every implication written out, with no step resting on "clearly" |
| Cited | Source opened, theorem number given, each hypothesis matched to this case |
| Computed | Exact range, method and code named. Says nothing outside that range |
| Conjectured | Stated as such, with the evidence |

If a claim would settle a known open problem, treat that as evidence of a gap and look for it before reporting. When a check removes a claim, correct every place that repeated it.

## Check a proof

- Read the final text without the working notes. For each step ask what it uses and whether that was established.
- Test the strongest lemma on small, degenerate and boundary cases. Try to break it before trying to confirm it.
- Check quantifier order, division by zero, strict versus weak inequality, equality cases and "without loss of generality".
- For a reduction, check its direction, that its size stays polynomial, and both directions of the equivalence. Membership and hardness are separate claims.

## Check a computation

- Use exact integers, fractions or symbolic values whenever equality matters. A float match is a hint.
- Reproduce a known small case first. Confirm the main result with a second method that shares no code.
- A search that finds nothing supports only the range searched. Report the range, the runtime and what was skipped.

## Report

Give the result, its label, and the first unproved step if there is one. "No confident solution" is a valid answer. Keep notation identical between the notes, the code and the write-up.
