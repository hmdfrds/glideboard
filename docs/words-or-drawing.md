# When words are better than a drawing

The same facts can need a drawing for one reader and a sentence, a list or a table for another. What decides is **what the reader has to do with the answer**. The number of things alone does not decide it.

| The reader has to | Give |
|---|---|
| know one result | a sentence |
| go through things one by one | a list |
| look up exact values | a table |
| find, check or understand something by position, size or links | a drawing |

**If the result is enough, say it in a sentence**, also when a drawing could show it. Draw when the reader has to find it, check it or see why.

Two more rules are our own and have no source below. If the answer hangs on a fact that is missing, ask for it first. If the reader names a form, use that form, unless it would say something false.

Here are three examples from the [guide](../examples/README.md). Each has one set of facts and two readers. Everything in them is invented.

## One result: a sentence

**“How long does the run take now?”**

> 14 minutes.

The drawing below says this too, in the sentence above its bars. For this question the bars add nothing.

**“I made the browser tests 6 minutes shorter and won only 1 minute. Show me what is in the way.”**

![Two timelines. Before, the browser tests end at minute 15 and the database tests at 14. After, the browser tests end at 9 and the database tests still at 14.](design/pictures/readme/pipeline-light.svg)

*[Parallel tests](../examples/readme/pipeline.glide). This reader wants to see why, and to check it. The lower half shows the database bar running on after the browser bar has ended, and the finish standing at its end.*

## Things to go through: a list

**“Look at the report of each job once, in any order.”**

- [ ] build
- [ ] browser
- [ ] database
- [ ] lint

In the drawing below, the reader would have to remember which boxes are done. The arrows suggest an order that this task does not have.

**“I want to add a job. Show me what each one waits for.”**

![Push leads to build. Build leads to browser, database and lint. All three lead to ready.](design/pictures/readme/jobs-lint-light.svg)

*[One more check](../examples/readme/jobs-lint.glide). This reader follows the arrows. The checklist leaves them out, and in words there would be seven links to put together.*

## Values to look up: a table

**“Copy the height at each visit into the plant record.”**

| Visit | Day | Height |
|---|---:|---:|
| first | 2 | 3 cm |
| bud | 4 | 5 cm |
| week | 7 | 9.5 cm |
| bend | 10 | 13 cm |
| last | 14 | 16 cm |

The plot below, on the right, names only 0 and 20 cm on its scale. Nobody can read exactly 9.5 cm from a dot there. That is why the report writes the readings under it as well.

**“Show me how the height changed over the two weeks.”**

![On the left a young plant beside a ruler. On the right five dots for the five visits, each higher than the one before. Below them the five readings in words.](design/pictures/basil-week.svg)

*[Basil visits](../examples/observations/basil.glide). This reader wants the course and not the values. One look at the dots shows that the plant was taller at each visit than at the one before. The dots say nothing about the days between the visits.*

## What supports this

| Case | Source | What it does not show |
|---|---|---|
| Sentence | “If a single number tells the story, use a callout value.” ([NSW Design System, Charts and graphs](https://designsystem.nsw.gov.au/methods/charts-and-graphs.html), read on 2 January 2027) | Our example was not tested |
| List | “Use lists to make blocks of text easier to read, and to break information into manageable chunks.” ([GOV.UK Design System, Lists](https://design-system.service.gov.uk/styles/lists/), read on 2 January 2027) | It is about running text. We found no source that compares a list with a drawing, so this case is our own judgement |
| Table | “If users need precise figures, use a table.” (NSW, the same page) | Our example was not tested |
| Drawing of a course | “Charts should be used when you want to show patterns, trends and relationships.” ([UK Government Analysis Function, Data visualisation: tables](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-tables/), 19 May 2022) | Our example was not tested |
| Drawing of links | 36 students solved a pulley problem from a diagram, a table or sentences. With diagrams it was “up to six times easier” than with sentences. ([Cheng 2004](https://adrenaline.ucsd.edu/kirsh/fileupload/Diagrams/whay_diagrams_are_worth.pdf)) | One kind of problem. The table was not better overall than the sentences |

**No reader has tested our three examples.** [#115](https://github.com/hmdfrds/glideboard/issues/115) plans a test of a one-page summary against a plain list.

## What we decided against

**A rule that only counts.** Earlier advice was “three items without links are a list” and “draw when there are at least four related things” ([#67](https://github.com/hmdfrds/glideboard/issues/67), [#275](https://github.com/hmdfrds/glideboard/issues/275)). Size can matter: the NSW page advises against a chart when “the dataset is too small”. But in each example above the facts stay the same and the better form changes. So a count alone cannot decide it.

**A check in the program** that says “this would be better as a table”. The file holds the facts. It does not say what the reader wants to do with them.

**A sentence about this in the short guide that we are writing for AIs who draw with Glide.** We told a small model (`claude-haiku-5-5`) about a drawing tool and asked what it would give first. It got 24 requests, each once without the rule and once with it. Twelve of them wanted a drawing and twelve wanted something else.

| The model chose | Without the rule | With the rule |
|---|---:|---:|
| a drawing, though something else was wanted | 1 of 12 | 1 of 12 |
| something else, though a drawing was wanted | 1 of 12 | 1 of 12 |

Before the run we had set the limit: with at most one unwanted drawing among the twelve without the rule, the rule stays out. [The result in #275](https://github.com/hmdfrds/glideboard/issues/275#issuecomment-8300805731) lists the limits of this trial. Two of them matter here. The model only said what it would do, and nothing was drawn. And the question itself hints that it need not draw.

A trial with the real description of the tool and no such hint could reopen this decision. So could a reader test in which one of these examples goes the other way.
