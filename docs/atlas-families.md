# Which picture answers the question?

The [atlas index](https://github.com/hmdfrds/glideboard/issues/105) names 228 forms in 49 families. Use the ID to find a form there. A family shares a question, but a result for one form covers only that case. The five [editing tasks](atlas.md) have executable checks. The other rows below propose tests.

## Five editing tasks

These families contain 21 forms. Try the named cases first. The other 16 need their own examples.

| Family and range | Case | Reader’s question and edit | Expected | Reject |
| --- | --- | --- | --- | --- |
| Classes & objects (D001–D003) | D001 · UML class diagram | Each Task has one List. Each List holds any number of Tasks. Allow tasks without a list. Which count changes? | `0..1` beside List, `0..*` beside Task. | Change the Task end. |
| Messages & time (D004–D007) | D004 · UML sequence diagram | Desk calls Store. Store replies Held to Desk and signals Held to Bay. Move Desk’s lane from first to last. Who gets the reply? | Desk gets the reply. Bay gets the signal. | Send both copies of Held to Bay. |
| Steps & decisions (D042–D045) | D042 · Process flowchart | Given Draft, Review, Pack, Review, insert Seal before the second Review. Rename that Review to Approve. What is the order? | Draft, Review, Pack, Seal, Approve. | Rename the first Review or Seal. |
| Compare & rank (D090–D095) | D090 · Horizontal bar chart | Roof has 999, Garden 1, Pond 0 and Well no measurement. Change Garden to 14. Which values can we read? | Garden 14, Roof 999, Pond 0, Well unrecorded. | Give Well zero or hide Garden’s count. |
| Counts & pictograms (D154–D157) | D154 · Icon array | Ten squares fill from the left. Raise the delivery count from 7 to 8. Which square fills? | Only the eighth. | Fill the ninth and leave a gap at eight. |

## Questions to revisit

Keep the other 33 general families in the index. None of these 156 forms has passed a new test here. Reopen a form when an author brings a question the current examples cannot answer. Try a sentence or a prepared drawing first.

| Family and range | Case | Reader’s question and edit | Expected | Reject |
| --- | --- | --- | --- | --- |
| Goals, activities & states (D008–D010) | D010 · UML state machine diagram | Packed can go only to Sent. Remove that transition. Can Packed still reach Sent? | No route remains. | Keep a route because both states remain. |
| Software structure (D011–D014) | D013 · UML deployment diagram | Only Pine runs the worker. Move it to Elm. Which host now runs it? | Elm alone. | Leave a copy on Pine. |
| Architecture at different scales (D015–D021) | D015 · C4 system context | Pine supplies readings to Beacon. Beacon alerts Jay. Replace Pine with Elm. Who receives alerts? | Jay. | Elm. |
| Infrastructure & operations (D022–D026) | D022 · Network topology | Can Gate reach Dock? Remove Gate–Dock, keeping Gate–Yard–Dock. | Yes, through Yard. | Declare Dock isolated. |
| Entities & database schemas (D027–D030) | D029 · Relational schema diagram | Each order points to one customer. Change the reference to one team per order. Which table does the key target? | Team only. | Relabel the key but keep the customer target. |
| Data movement & lineage (D031–D035) | D034 · Column lineage graph | Net feeds Total and Audit. Switch only Total’s input to Gross. What feeds Audit? | Net still feeds Audit. Gross feeds Total. | Rewire both consumers. |
| People & responsibilities (D053–D055) | D053 · Organization chart | Jay and Pip report to Ash. Move only Jay to Fern. Who reports to whom? | Jay to Fern, Pip to Ash. | Move both. |
| Capabilities & value (D056–D059) | D056 · Capability map | East and West can pack. Remove packing from East. Which site still packs? | West alone. | Remove packing everywhere. |
| Strategy & portfolio (D060–D063) | D063 · Impact–effort matrix | Effort below 3 is low, otherwise high. Raise effort on a high-impact job from 2 to 4. Where does it land? | High effort and high impact. | Change the impact or keep effort low. |
| Schedules & dependencies (D064–D068) | D067 · Critical path view | Two jobs start together and take 3 and 5 days. A 2-day job waits for both. Raise 3 to 6. How long does all the work take? | Seven days becomes eight. The longer first job changes. | Add all three durations to get 13. |
| Boards & work in progress (D069–D072) | D069 · Kanban board | Move one of three active jobs to Done. How many remain active? | Two. Done gains one. | Copy the card and leave three active. |
| Journeys & service delivery (D073–D077) | D075 · Service blueprint | Only stock check and receipt are visible to the customer. Move stock check to staff-only work. What stays visible? | Receipt alone. Staff still check stock. | Keep the check visible or delete it. |
| Screens & navigation (D078–D081) | D079 · User flow | Guests can save directly. Add a sign-in check on the only path to Save. Can someone still save while signed out? | No. Sign in first. | Leave a shortcut. |
| Improvement & diagnosis (D082–D086) | D083 · Pareto chart | Only dents and stains count. Raise dents from 2 to 6, keeping stains at 5. Which ranks first? | Dents lead by one. | Keep stains first. |
| Workshops & group thinking (D087–D089) | D089 · Dot-voting board | Pine has 4 votes and Elm has 3. Move one vote from Pine to Elm. Who leads? | Elm leads 4–3. Seven votes remain. | Add to Elm without subtracting from Pine. |
| Change over time (D096–D101) | D097 · Step chart | What price held at noon? Move the 2-to-5 step from 11:00 to 13:00. | At noon the price was 2. | Interpolate or report 5. |
| Composition (D102–D106) | D103 · 100% stacked bar chart | Only red and blue pieces count. Increase red from 6 to 8, keeping blue at 2. What share is blue? | 25% becomes 20%. | Keep 25%. |
| Dashboards & targets (D107–D112) | D109 · Variance bars | Move the target from 10 to 13. What is the variance of an actual 12 from that target? | One below target. | Keep a positive gap of two. |
| Spread & frequency (D113–D118) | D113 · Histogram | Bins cover [0,10) and [10,20). Replace 9 with 10 among 2, 9, 12. Which bin gains a sample? | The second. Counts go from (2, 1) to (1, 2). | Count 10 twice. |
| Patterns & diagnostics (D119–D125) | D119 · Scatter plot | A and B both start at (2,3). Raise A to (2,4). Which mark moves? | Only A moves. B stays at (2,3). | Move both marks. |
| Ranges & uncertainty (D126–D130) | D126 · Range plot | Does the range include 8? Lower the closed upper end of [3,9] to 7. | No, the range is [3,7]. | Change the label but leave the endpoint at 9. |
| Balances & periodic values (D131–D135) | D131 · Waterfall chart | Start at 10 and add 4. Raise the last loss from 2 to 3. What remains? | Eleven. | Add the loss and report 17. |
| Conversion & return visits (D136–D140) | D136 · Funnel chart | Of 100 starters, 40 finish. Correct starters to 80. What fraction finish? | One half. | Keep 40%. |
| Quantities that move (D141–D144) | D141 · Sankey diagram | Ten crates go six east and four west. Reroute two eastbound crates west. How many reach each side? | Four east and six west, ten total. | Keep six east and send six west. |
| Hierarchy & networks (D145–D150) | D146 · Rooted tree | Who is the parent of F? Move E and its child F from A to B. | F still belongs directly to E. | Make F a sibling of E. |
| Version history (D151–D153) | D152 · First-parent history | M has parents A then B. A is newer. Reverse the order. Which parent follows M on the first-parent path? | B. | Follow A by timestamp. |
| Infographic storytelling (D158–D163) | D158 · Annotated chart | Which point does the note explain? Move the labelled event from day 3 to day 5. | The note follows the event to day 5. | Leave its pointer on day 3. |
| Labels & illustrated instructions (D164–D167) | D164 · Labeled illustration | Drive is the left wheel and Guide the right. Swap positions. Where does Drive’s label point? | The right wheel. | The left wheel. |
| History & evidence (D168–D172) | D170 · Interval timeline | Intervals include the start and exclude the end. Shorten [4,8) to [5,8). Does it overlap [2,5)? | No. Only the later interval contains 5. | Count 5 twice. |
| Geography & comparison (D179–D183) | D180 · Choropleth map | Which region has more cases per hundred? Change East from 6 of 20 to 6 of 60 against West at 4 of 20. | West leads with 20 per hundred against 10. | Rank by the raw counts. |
| Routes & timetables (D184–D187) | D187 · Timetable | How long is the trip from 23:55? Change arrival from 24:05 to 24:10 on the same service day. | Fifteen minutes. | Put arrival before departure. |
| Ideas, evidence & choices (D204–D208) | D206 · Argument map | Note N supports only A. Move its link to B. Which claim does N now support? | B alone. | Leave A linked too. |
| Sets & logical relationships (D209–D212) | D209 · Venn diagram | Two objects are in both A and B. Add one object from A alone to B as well. How many now belong to both? | Three. The union stays the same. | Double-count the object in the union. |

## Questions for a domain reviewer

These 11 families cover 51 forms. The examples state fictional facts for review. Before proposing any semantics, ask a practitioner to check the assumptions, source convention and rejected alternative. No specialist review is claimed here.

| Family and range | Case | Reader’s question and edit | Expected | Reject |
| --- | --- | --- | --- | --- |
| Requirements & systems models (D036–D041) | D036 · SysML v1 requirement diagram | Test T links only to A. No results are recorded. Redirect it to B. What evidence does B have? | A link to T with an unknown result. | Claim B passed. |
| Business process notation (D046–D049) | D046 · BPMN process diagram | Packing and labelling are parallel tasks. Change the shipping rule from either task to both. Can a packed box ship before labelling? | No. Wait for both tasks. | Ship after packing alone. |
| Rules & case work (D050–D052) | D051 · DMN decision table | Rule R includes values at least 10. Raise the lower bound to 11. Does 10 still qualify? | No. | Keep the old match. |
| Language & grammar (D173–D175) | D175 · Token alignment | In “we sail”, token 2 aligns with X. Insert “often” before “sail”. What now aligns with X? | “sail”, now token 3. | “often”, still token 2. |
| Movement & plays (D176–D178) | D176 · Play diagram | Jay passes to Fern, who is closer to Jay than Pip is. Swap the receivers’ positions. Who gets the pass? | Fern, now farther away. | Pip, now nearer. |
| Rooms & spatial sections (D188–D192) | D188 · Floor plan | Move the room’s only doorway from the hall wall to the yard wall. Where does it open? | The yard. | Keep the hall connection. |
| Products & assemblies (D193–D196) | D195 · Exploded view | Pin P fits Handle and Q fits Wheel. Swap positions so Q is nearer Handle. Which pin fits Handle? | P. | Q by distance. |
| Wires, logic & signals (D197–D203) | D198 · Logic gate diagram | What is the output at inputs 1 and 0? Replace AND with OR. | The output changes from 0 to 1. | Keep the AND result. |
| Geometric constructions (D213–D216) | D215 · Vector diagram | Where is the tip? Move the origin of vector (3,2) from (0,0) to (1,4). | At (4,6). | Leave the tip at (3,2). |
| Scientific views & motion (D217–D224) | D217 · Position trace | The cart was at 4 m at second 2 and 7 m at second 3. Correct the latter to 9 m. Which point moves? | At second 3 it moves by 2 m. At second 2 it stays at 4 m. | Move both points. |
| Research evidence & figures (D225–D228) | D225 · Study selection flow diagram | Two reports cover one study. Add a third about that same study. How many studies? | Three reports describe one study. | Count three studies. |

## Related work

[Computing lessons](https://github.com/hmdfrds/glideboard/issues/112) compare the picture with a separate trace. Keep that distinction here. Swapping two names preserves the words on the page while changing which object each name belongs to. The address and pipeline examples do not establish message kinds for D004 or execution dependencies for D032.

[Row sheets](https://github.com/hmdfrds/glideboard/issues/113) ask whether several records share a scale. That is useful for D110, small multiples. Try two keys with equal measurements, reverse their order and raise only one. Neither a matching scale nor a row sheet tests the optional gap in D090. Keep those checks separate.

## What counts as evidence

For each of the remaining 223 forms, state the question and an edit with an observable effect. Work out the answer independently before drawing, including what must stay fixed. Check the source, the picture and the written reading. Substitute the plausible wrong result and show the check fails. Record the revision, independent repeat and limits on the linked issue before changing the decision.

Use [the example route](https://github.com/hmdfrds/glideboard/issues/67) to test discovery and [the reader kit](https://github.com/hmdfrds/glideboard/issues/70) to compare tasks with people. Record [real device and speech evidence](https://github.com/hmdfrds/glideboard/issues/25) separately.
