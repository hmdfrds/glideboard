# When words are better than a drawing

The same facts can need a drawing for one reader and a sentence, a list or a table for another. What decides is **what the reader has to do with the answer**. The number of things does not decide it.

| The reader has to | Give |
|---|---|
| know one fact | a sentence |
| go through things one by one | a list |
| look up exact values | a table |
| see a position, a size or a link | a drawing |

If one fact is missing and the answer hangs on it, ask for it first. If the reader names a form, use that form unless it would say something false.

Here are three examples from the [guide](../examples/README.md). Each has one set of facts and two questions. Everything in them is invented.

## One fact: a sentence

**“How long does the run take now?”**

> 14 minutes.

The drawing below says this too, in the sentence above its bars. For this question the bars add nothing.

**“The browser tests take 6 minutes less. Why does the run end only 1 minute earlier?”**

![Before, the browser tests end at minute 15 and the database tests at 14. After, the browser tests end at 9 and the database tests still at 14.](design/pictures/readme/pipeline-light.svg)

*[Parallel tests](../examples/readme/pipeline.glide). Now the drawing wins. The database tests did not get shorter, and the run waits for them.*

## Things to go through: a list

**“Look at the report of each job once, in any order.”**

- [ ] build
- [ ] browser
- [ ] database
- [ ] lint

In the drawing below, the reader would have to remember which boxes are done. The arrows suggest an order that this task does not have.

**“Which jobs can run at the same time?”**

![Push leads to build. Build leads to browser, database and lint. All three lead to ready.](design/pictures/readme/jobs-lint-light.svg)

*[One more check](../examples/readme/jobs-lint.glide). Now the drawing wins. Browser, database and lint each wait for build, and no arrow leads from one of them to another. The list cannot show that.*

## Values to look up: a table

**“Copy the height at each visit into the plant record.”**

| Visit | Day | Height |
|---|---:|---:|
| first | 2 | 3 cm |
| bud | 4 | 5 cm |
| week | 7 | 9.5 cm |
| bend | 10 | 13 cm |
| last | 14 | 16 cm |

The plot below names only 0 and 20 cm on its scale. Nobody can read exactly 9.5 cm from a dot there. That is why the report writes the readings under the plot as well.

**“Between which two visits did the plant grow fastest?”**

![Five dots rise from left to right. The steepest rise is from the second dot to the third.](design/pictures/basil-week.svg)

*[Basil visits](../examples/observations/basil.glide). Now the plot wins. The steepest rise is from day 4 to day 7. With the table the reader has to divide four times.*

## What supports this

| Case | Source | What it does not show |
|---|---|---|
| Sentence | “If a single number tells the story, use a callout value.” ([NSW Design System, Charts and graphs](https://designsystem.nsw.gov.au/methods/charts-and-graphs.html), read on 2 January 2027) | Our example was not tested |
| Table | “If users need precise figures, use a table.” (same page). “Charts should be used when you want to show patterns, trends and relationships.” ([UK Government Analysis Function, Data visualisation: tables](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-tables/), 19 May 2022) | Our example was not tested |
| List | “Use lists to make blocks of text easier to read, and to break information into manageable chunks.” ([GOV.UK Design System, Lists](https://design-system.service.gov.uk/styles/lists/), read on 2 January 2027) | It is about running text. We found no source that compares a list with a drawing |
| Drawing for links | 36 students solved a pulley problem from a diagram, a table or sentences. With diagrams it was “up to six times easier” than with sentences. ([Cheng 2004](https://adrenaline.ucsd.edu/kirsh/fileupload/Diagrams/whay_diagrams_are_worth.pdf)) | One kind of problem. The table was not better overall than the sentences |

These are published guides and one experiment about other material. **No reader has tested our three examples.**

## What we decided against

**A rule that counts**, such as “three items without links are a list”. In each example above the facts stay the same and the better form changes, so a count cannot decide it.

**A check in the program** that says “this would be better as a table”. The file holds the facts. It does not say what the reader wants to do with them.

**A sentence about this in the short guide for AIs.** We gave 24 requests to a small model (`claude-haiku-5-5`), each once without the rule and once with it. Twelve of them wanted something other than a drawing. It drew for one of those twelve, with the rule and without it. Before the run we had set the limit: with at most one wrong answer without the rule, the rule stays out. [The result in #275](https://github.com/hmdfrds/glideboard/issues/275#issuecomment-8300805731) has the numbers and the limits. One of them matters here: the prompt asked what the model would give first, which hints that it need not draw.

A trial with the real description of the tool and no such hint could reopen this decision. So could a reader test in which one of these examples goes the other way.
