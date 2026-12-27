# Which words have to be present?

[Issue #46](https://github.com/hmdfrds/glideboard/issues/46) · [Conditional drawings](../conditions.md) · [CLI controls](../../tools/check_conditions.py)

A report says “Open” for the current record. Another record contains an empty note. The unused answer consists of a nonbreaking space, the note and an ideographic space. A later change can reveal an answer that contains no words. Check it when the drawing is read.

```mermaid
flowchart LR
  R["Each selectable row"] --> M["Main reading"]
  R --> A["Then"]
  R --> B["Else"]
  M --> T["Check each sentence after substitution"]
  A --> T
  B --> T
  T -->|Blank| D["Point to the quoted sentence"]
  T -->|All pass| I["Emit the chosen words and source links"]
```

The diagram describes validation order. A missing test result withholds the conclusion. It cannot hide an invalid arm.

## The decision

A required label, choice or resolved sentence must contain a character outside Unicode `White_Space`. Preserve the author's spelling and the distinction between a missing cell, an empty string, a recorded space and an ordinary word. A note can be empty. A sentence such as `"Note {p.note}"` can still explain that note. Leaving only `"{p.note}"` fails when the note is empty.

The [Unicode property table](https://www.unicode.org/Public/17.0.0/ucd/PropList.txt) gives the 25 test characters. The scanner rejects certain controls first. The other cases go through Blood's `std.text.is_whitespace`. A [required string in .NET](https://github.com/dotnet/runtime/blob/v10.0.0/src/libraries/System.ComponentModel.Annotations/src/System/ComponentModel/DataAnnotations/RequiredAttribute.cs) provided a precedent. The behaviour of the compiled Blood reader decides this case.

For complete decoded runs, a character outside that set must occur in at least one run. Start with a fresh flag for each sentence. Once the flag is true, skip further whitespace scans. Continue resolving fields, retaining empty links and charging their costs. The main reading cannot supply the flag for a branch. There is one pass per row, or one for a drawing without a table. The older `glide rows 1` path keeps its own rules.

A quoted label or choice still has a 256-byte budget. Each written caption has up to 2,048 bytes between its quotes. The complete reading reserves one separator and the largest of either arm or its missing notice for each test. It must fit in 4,096 bytes. Missing tests used only in artwork need space for their notices too. A declared but unused test adds no notice.

## What the council challenged

Four proposals went to two independent checkers and two testers who saw the claims without the proposed proofs. Two reviewers then traded counterexamples. A separate synthesis and critique left the decision open until a compiled failure and a repair could be compared.

| Proposal | Counterexample or limitation | Decision |
|---|---|---|
| Apply one required-text predicate after substitution | Joining the main reading and both arms would let “Open” hide a blank answer. | Use the same predicate, reset it per sentence. |
| Verify the displayed word against its typed cell | A missing value and a note saying “not recorded” can have identical displays. | Test the tag, identity and expression as well. |
| Carry one flag while resolving words | Returning on the first nonblank part would skip invalid references and byte charges. | Only stop scanning for whitespace. |
| Report each error at its origin | A row span does not identify a faulty hidden arm. An empty quote has no first run. | Retain the actual token. A constant error has no responsible row. |
| Combine complete source ranges with row-aware diagnostics | Blank content can come from several substitutions. | Name the row for a field-dependent failure and the test and arm where applicable. |
| Compare inspection with a fresh composition | A detached copy might have stale metadata. | Recompose from the exact source, pick and setting. Compare complete and focused results. |
| Enforce every link again on export | Ordered spans alone miss an omitted group or a reference redirected into literal braces. | Check both the written placeholder and its displayed value. Keep source identity with the caller. |

Independent challenges removed an unverified source date and narrowed the claim about the old diagnostic. A syntactically empty sentence failed before row resolution. A nonempty sentence could fail after substitution and point at the wrong part of the document. Small string experiments were useful for finding these controls. Only the compiled results below count as product evidence.

## Repeat the failure

[The original head](https://github.com/hmdfrds/glideboard/commit/615975b43f50e210e807cfe192ecfdc9a9ff990b) and the candidates were built with Blood 0.0.21. Use the same `hidden_readings` fixture in [the check script](../../tools/check_conditions.py). It starts with a UTF-8 byte order mark, uses CRLF and has no final newline. The line below shows the unusual spaces by name. The fixture contains the real characters.

```text
say if wet then "Open" else "<U+00A0>{p.note}<U+3000>"
```

| Check | Observation |
|---|---|
| Original, either pick | Both rows produced “Open”. The hidden blank escaped detection. |
| First correction against the original | Of 132 paired inputs, 68 invalid cases changed from success to refusal. The other 64 results agreed. Sixteen non-ASCII spaces account for 64 changes across the main reading, two arms and a label. Four more cases varied substitutions or evidence. |
| A Unicode check alone | It refuses the hidden blank but points to the row name at 4:2, bytes [95,98). |
| Source-aware diagnostic | The candidate returned 1 with empty stdout and named wet, else, fog and the full quote at 12:29, bytes [272,287). |
| Two repairs | An X in the empty cell permits the drawing. Adding Note to the sentence permits a genuinely empty note. The word spans [280,288) and cell [101,103). |
| Projection and source identity | Both views were consistent for two picks, two orders and equal display text. |
| Boundaries | The caption and reading comparisons passed just under, at and over 2,048 and 4,096 bytes. |

## When two words look identical

The [private writer test](../../cmd/glide/art_output_tests.blood) compares a missing value with the text “not recorded”. Both fields display the same words. The test redirects the first word to the second field while leaving its source range untouched. The third field contains an empty string.

| Change to the evaluated result | Check the selected key, cell address and displayed text | Also check the source placeholder |
|---|---|---|
| Keep all three words | Accepted | Accepted |
| Redirect the first link to the second field, full inspection | Accepted | Refused |
| Redirect it again, focused inspection | Accepted | Refused |
| Give the empty field stale display text, full inspection | Refused | Refused |

The simpler control removed only the check of the written reference and adjusted the two redirection expectations. We first expected the existing cell writer to be enough. The two incorrect links in the control led us to check the written placeholder before asking that writer to check the cell and its displayed value.

The CLI builds a fresh composition from the supplied bytes, pick and setting. To check its error path, a disposable build forced the private writer to refuse the fixture. Both full and focused inspection returned `invalid_output` with empty standard output. The production source contains no such trigger.

A detached decision can check operand kinds, operators and results. Even the full private writer cannot establish the identity of a source revision. For example, changing the declaration to select a different existing key can leave both keys and all measured cells intact. Recompose after changing the source. A matching substring can also occur inside escaped braces. The [CLI check](../../tools/check_conditions.py) verifies the actual span in a freshly parsed example with both spellings. See [the inspection steps](../conditions.md#inspect-and-compare).

## When two answers look identical

The [earlier integration](https://github.com/hmdfrds/glideboard/commit/874886ce7a0213d29f4f6e0656a9baee3cd97374) includes another way to redirect evidence in a private test. Two conditions give the same answer for opposite reasons.

```text
drive x = 1 in 0..1 step 1
test a = x == 1
test b = x == 0
```

After a frame and the main reading, add these two lines.

```text
say if a then "Same" else "Other"
say if b then "Other" else "Same"
```

The [writer test](../../cmd/glide/decision_tests.blood) changes just the first answer's condition link to the second. Both decisions are valid and both answers say “Same”. Both full and focused inspection accepted the swap in a control built from the earlier integration. Only the test expectations differed from the new regression. The regression requires refusal in both views.

The CLI rebuilds the result on every command. We found no way to submit the changed object. A [separate command comparison](../../tools/check_conditions.py) varies the observation, then makes it unavailable. Check both equal answers, two notices, the separators and every choice in the full and focused reports.

A word taken from a quotation must lie inside its chosen arm. The reader also generates text. A separator and a notice use the name of the test. Requiring them to lie inside the quotation would reject the lock. For a test used only in drawings, the notice points to its first use even when the caller asks about a later frame. A private check of individual links cannot detect removal of an entire word and its binding. Always start from the current source.

## Limits and follow-up

Checking a character property cannot guarantee a visible glyph, correct prose or audible speech. A zero-width space falls outside the tested whitespace set. Combining marks, joiners and the original normalization form survive. The trial viewer's field descriptions have [a separate comparison in #76](https://github.com/hmdfrds/glideboard/issues/76). Listening on a device remains in [#25](https://github.com/hmdfrds/glideboard/issues/25).

No timing result is claimed. The flag costs constant space per active sentence. The diagnostic retains a source range. Reopen the decision if supported text is rejected, a blank arm survives a legal selection, a valid empty field loses its link, or a new rendering surface needs a stronger guarantee.
