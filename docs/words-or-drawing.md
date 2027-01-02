# When words are better than a drawing

The same facts can need a drawing for one reader and a sentence, a list or a table for another. What decides is **what the reader has to do with the answer**. The number of things alone does not decide it.

| The reader has to | Give |
|---|---|
| know one result | a sentence, or the number alone |
| go through things one by one | a list, numbered if the order is fixed |
| look up exact values | a table |
| find, check or understand something by its position, its size or its links | a drawing |

**If the result is enough, say it in a sentence**, also when a drawing could show it. A drawing is for a reader who still has to find, check or understand something, and does it by position, size or links.

Steps in one fixed order, such as a recipe, are a numbered list.

Three more rules are our own and have no source below. Draw steps when they split, meet or overlap in several places. If the answer hangs on a fact that is missing, ask for it first. If the reader names a form, use that form, unless it would say something false.

Here are three examples from the [guide](../examples/README.md). Each has one set of facts and two readers. Everything in them is invented.

## One result: a sentence

**“How long does the run take now?”**

> 14 minutes.

The drawing below says this too, in the sentence above its bars. For this question the bars add nothing.

**“The browser tests are 6 minutes shorter, and the whole run only 1 minute? Something is wrong there.”**

![Two timelines. Before, the browser tests end at minute 15 and the database tests at 14. After, the browser tests end at 9 and the database tests still at 14.](design/pictures/readme/pipeline-light.svg)

*[Parallel tests](../examples/readme/pipeline.glide). This reader does not believe the result and wants to check it. The lower half shows the database bar running on after the browser bar has ended, and the finish standing at its end.*

## Things to go through: a list

**“Look at the report of each job once, in any order.”**

- [ ] build
- [ ] browser
- [ ] database
- [ ] lint

In the drawing below, the reader would have to remember which boxes are done. Two of the boxes, push and ready, are not jobs. (Lint is a check for style and common mistakes in code.) The arrows suggest an order that this task does not have.

We claim only that the list is enough here. Nothing in the question asks for a link, a place or a length. We do not claim that the drawing is slower for this. We found no study of such a case.

**“I want to add a job, and I am still trying out where.”**

![Push leads to build. Build leads to browser, database and lint. All three lead to ready.](design/pictures/readme/jobs-lint-light.svg)

*[One more check](../examples/readme/jobs-lint.glide). For each place this reader asks again what comes before it and what has to wait. The drawing keeps all seven links in view. For one of these questions a sentence would do.*

## Values to look up: a table

**“Copy the height at each visit into the plant record.”**

| Visit | Day | Height |
|---|---:|---:|
| first | 2 | 3 cm |
| bud | 4 | 5 cm |
| week | 7 | 9.5 cm |
| bend | 10 | 13 cm |
| last | 14 | 16 cm |

The plot below, on the right, names only 0 and 20 cm on its scale. Nobody can read exactly 9.5 cm from a dot there. That is why the readings stand under it as well.

**“Did the height rise evenly over the two weeks? I want to compare the steps.”**

![On the left a young plant beside a ruler. On the right five dots for the five visits, each higher than the one before. Below them the five readings in words.](design/pictures/basil-week.svg)

*[Basil visits](../examples/observations/basil.glide). The visits are not equally far apart. The dots stand at their real distance in days, so this reader can compare how steep each step is. With the table that takes a division for each step. The dots say nothing about the days between the visits.*

## What supports this

| Case | Source | What it does not show |
|---|---|---|
| One result | “If a single number tells the story, use a callout value.” ([NSW Design System, Charts and graphs](https://designsystem.nsw.gov.au/methods/charts-and-graphs.html), read on 2 January 2027) | A callout value is a number that stands alone. The sentence is our own step from there. Our example was not tested |
| List | “Use lists to make blocks of text easier to read, and to break information into manageable chunks.” “Use numbered lists instead of bulleted lists when the order of the items is relevant.” ([GOV.UK Design System, Lists](https://design-system.service.gov.uk/styles/lists/), read on 2 January 2027) | It is about running text |
| Finding a name | 62 people looked for one country among 10. Sorted by letter, the average time was 2.9 with a list and 2.9 with a cloud of words. In no order it was 3.2 and 3.4. ([Halvey and Keane 2007](https://archives.iw3c2.org/www2007/htmlposters/poster988/index.html), table 1, read on 2 January 2027) | A cloud of words has no boxes and no links, and its letters had three sizes chosen at random. The table names no unit, and the paper reports no test of significance. The order helped more than the form |
| List or drawing of links | Eight blind people read networks of 20 people by touch, as a list and as two kinds of drawing. Average seconds to find a path: 116 with the list, 18 and 26 with the drawings. To say whether two people are linked: 25, and 6 with both drawings. To count the friends of three people: 36, and 42 with both, which is no significant difference. ([Yang and others 2020](https://arxiv.org/abs/2003.14274), tables 6, 8 and 12, read on 2 January 2027) | It is a small study, and they read with their fingers. One of them could not find the path with the list. The drawings had no names on them, and the people asked about were marked. The authors write that studies with sighted readers “have not included a textual representation”. Nobody had to tick anything off |
| Table | “If users need precise figures, use a table.” (NSW, the same page) | Our example was not tested |
| Drawing of a change | “Charts should be used when you want to show patterns, trends and relationships.” ([UK Government Analysis Function, Data visualisation: tables](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-tables/), 19 May 2022) | The same page advises tables when “you want users to compare values”. We read this as exact values. Our example was not tested |
| Drawing of links | 36 students solved a pulley problem from a diagram, a table or sentences. With diagrams it was “up to six times easier” than with sentences. ([Cheng 2004](https://adrenaline.ucsd.edu/kirsh/fileupload/Diagrams/whay_diagrams_are_worth.pdf)) | One kind of problem. It shows that a drawing can be easier, not that one is needed. The table was not better overall than the sentences |

**No reader has tested our three examples.** [#115](https://github.com/hmdfrds/glideboard/issues/115) plans a test of a one-page summary against a plain list. Our [atlas of 228 forms](https://github.com/hmdfrds/glideboard/issues/105) names a simpler alternative for each form. For a flowchart it is: “Use a numbered list when everyone follows the same steps.”

## What we decided against

**A number as the limit.** [Earlier advice in #67](https://github.com/hmdfrds/glideboard/issues/67#issuecomment-8117376036) was: “Draw when there are at least four related things, an order in time, one thing inside another, or a comparison. Use words when the answer is one sentence or one value.” We keep this, without the “at least four” and with the numbered list for steps in one fixed order. Size can matter: the NSW page advises against a chart when “the dataset is too small”. But in each example above the facts stay the same, and what the reader needs changes. So no number of things decides it alone.

**A check in the program** that says “this would be better as a table”. The file holds the facts. It does not say what the reader wants to do with them.

**A reader test of our own, for now.** It would show the same facts as a list and as a drawing, with one question that suits each. To see that one form takes 1.5 times as long, we estimate 12 to 70 people, depending on the question. That follows from how much the times of the touch readers above differed (tables 6, 8, 10 and 12 of their study). The result would change nothing in Glide today. Glide shows some graphs as [lists, which leave nothing out](graph-groups.md#the-picture): those with groups, or with words or names on their links, and those whose drawing would hide an arrow or not fit. It does not choose by what is easier to read. A part of the program that does would bring this test back.

**A sentence of this advice in the short guide that we are writing for AIs who draw with Glide.** We told a small model (`claude-haiku-5-5`) about a drawing tool and asked what it would give first. It got 24 requests, each once without the sentence and once with it. Twelve of them wanted a drawing and twelve wanted something else.

| The model chose | Without the sentence | With the sentence |
|---|---:|---:|
| a drawing, though something else was wanted | 1 of 12 | 1 of 12 |
| something else, though a drawing was wanted | 1 of 12 | 1 of 12 |

Before the run we had set the limit: with at most one unwanted drawing among the twelve without the sentence, it stays out. [The result in #275](https://github.com/hmdfrds/glideboard/issues/275#issuecomment-8300805731) lists the limits of this trial. Three of them matter here. The model only said what it would do, and nothing was drawn. The question itself hints that it need not draw. And single requests decide the result: for one that asks what lies inside what, an indented list could serve as well. Counted that way, two would be wrong without the sentence, and by our limit nothing would be decided.

A trial with the real description of the tool and no such hint could reopen this decision. So could a reader test in which one of these examples goes the other way.
