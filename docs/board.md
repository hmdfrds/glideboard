# Embedding the existing board

Use [`pkg/board`](../pkg/board/) for `.board` text, layout, routing, comparisons and edits. [`pkg/boardview`](../pkg/boardview/) measures and draws a board and converts input into messages. Neither package reads a file. The Blood board reader implements a subset of [D2 notation](https://d2lang.com). The [Glide 1 programs](cli.md) use a separate reader.

To put one scene on a page, [export a static SVG](board-svg.md) from this checkout. The command uses the same board painter as the window.

## Use the released packages

Use the Blood version of your pair, 0.0.25 for v0.1.3, and pin `board` and `boardview` together. The `main` branch builds with 0.0.28. Check [the v0.1.3 release record](https://github.com/hmdfrds/glideboard/issues/174) for the published tag, full merge commit, both package hashes and fresh installations by commit and tag. Until both checks are recorded, keep your current pair. Review the [caller changes](#upgrade-from-v012) before adopting the new version. These packages read `.board` files. The `.glide` programs remain experimental.

The [small external caller](../tools/board_consumer/package.blood.in) imports both packages. Take it from the same tag that you pin, because the caller on `main` also tests what is newer. Replace each `PIN` with `tag: "v0.1.3"`. Keep the UI dependency and explicit grants in that example. From the next release on, which needs Blood 0.0.28, each `Grant` also names its source, `source: .Blood`, as the caller on `main` does. Leave that field out for v0.1.3. A host using both can put these declarations in its `deps` list.

```blood
Dep { name: "board", source: .Git { url: "https://github.com/hmdfrds/glideboard.git", tag: "v0.1.3", path: "pkg/board" } }
Dep { name: "boardview", source: .Git { url: "https://github.com/hmdfrds/glideboard.git", tag: "v0.1.3", path: "pkg/boardview" }, allow_ffi: true }
```

Resolve the lock in an isolated checkout without local copies. Check the commit, package path, version and hash before using the result. Keep the direct `board` edge free of `allow_ffi`. Giving it a different permission from the sibling edge made resolution fail in the application trial.

### Original transfer

The original [`v0.1.0`](https://github.com/hmdfrds/glideboard/tree/v0.1.0) tag remains at [`271d425`](https://github.com/hmdfrds/glideboard/commit/271d425da746230e1de567723644f070d595e70a). The hashes and application results below describe that first transfer.

| Path | Blood package hash at `v0.1.0` |
|---|---|
| `pkg/board` | `blake3:3d5677b72174d26c71459972a17899109ad92e6afde91aef06473702816ae5c3` |
| `pkg/boardview` | `blake3:ef645c280c8fc3148f9a6bdb018937bc50f7053ea74cd2de92b959be112a67c1` |

```mermaid
flowchart LR
 T["v0.1.0"] --> S["Small external caller"]
 T --> A["Isolated application caller"]
 S --> B["Both library hashes"]
 A --> B
 B --> P["Light and Dark capture check"]
 B --> W["Editor, wiki, chat and sidebar tests"]
```

The small caller used ten dependencies. The pinned application used 19. Both resolved the same packages. The [transfer evidence](https://github.com/hmdfrds/glideboard/issues/4) includes the exact image comparison and the trial with the application's local copies removed.

### Upgrade from v0.1.2

Upgrade the two packages together. Keep the old source, lock and a copy of every original board. Before enabling edits, run the [search for label blocks](#words-between-bars) on tracked boards and inspect generated examples and snippets. Check runtime values separately. Compare both readers on copies, including inactive scenes and labels hidden by later assignments. Run the old reader in an isolated process. It can stop on an arrow with a multibyte endpoint or a nested scene name. Even `a -> b` can begin with three extra bytes if the file has a byte order mark. Inspect failed inputs as raw text before accepting any edit.

| What to check | Action for the caller |
| --- | --- |
| A saved selection or an edit | When changing readers or restoring saved state, start with `boardview.State.of` on the original text. Use `take` for changed text under the same reader. It returns early on identical bytes. Resolve the current scene and `Node.id` again. Check the returned scene and `at` even if `light` succeeds. Search can match the first name without regard to case. For example, `A` and `a` can have the same label. Use the exact current id for a `Set`. Check the whole parent chain for [names containing dots](#names-in-quotation-marks) before applying an old position. |
| `a: Oak` followed by `"a" -> b` and `"a".label: Bud` | The old reader drew three cards. The new one draws two. The arrow starts at `a` and the later label wins, so editing `a` can replace `Bud`. If the second card was deliberate, give it a distinct name in a copy before upgrading. Change its endpoints and settings in every scene and read the copy in both versions. |
| A nested `steps` card or spaces around a dot | Compare the scene and card that own each setting before dragging or using Tidy. For example, `a. left: 5` beside `a: Oak` can become a removable position. Check tables too. In `t { shape: sql_table; style . fill: red }` a v0.1.2 column now colours the table. Quote the entire field name as `"style . fill"` to keep that column. |
| A bar against the colon | Compare every block opener, including a note. For example, the old reader could save `a.label: Pine` between `note:\|md` and a line containing only `\|`. The new reader treats the saved line as part of the note. A single space before the bar already did this in v0.1.2. With `a: Oak` above, the card now says Oak. Two spaces or a tab after the colon can have the same effect. If Pine is a setting, move it to its own line after the closing bar. |
| A setting after the closing bar | `\|; a.label: Ash` now takes effect and can hide a saved `a.label: Pine`. Even if both say `Pine`, the old editor can replace the first and the new editor the last. Check which line changes on a copy. Decide which setting should win. Put each on a separate line in that order. A comment after the bar still hides the rest of its line. With `note: \|md Oak \|; b: Bud` on one line, the previous reader could take subsequent settings as content until it saw another closing bar. Compare the following lines as well. |
| An action or a picture | Compare `link`, `icon` and shape on **each card in each scene**, even if `s.links()` and `s.photos()` are unchanged. A setting after a closing bar can now give a card a link or assign it a picture already used on the board. A web address can appear in `Out.Enter` while `s.links()` is empty. Decide whether to follow each actual destination at the time of the action. |
| A tab before `#` in a name | Review the arrow ends and settings too. A saved `a` followed by a tab and `#b.label: Pine` now ends at `a`, with the rest in a comment. Give the card an unambiguous identifier and update its references in a copy. |
| A scene removes and recreates a card | Try `a` followed by `scenarios: { late: { a: null; a } }`. Both scenes show `a`. Renaming it to `Pine` in `late` used to change only the base. It now changes only `late`, even when an arrow such as `a -> b` recreates the card. A saved base edit can still succeed against the same bytes. Discard it and ask again. Without `a: null;` the label is inherited and the base edit reaches both scenes. |
| A batch of edits | Apply the complete `Write` with `board.applied` on the revision the user saw. `Set` takes `label`, `style.fill`, `left` or `top` on an existing card. `None` refuses the whole batch. `Some` can contain unchanged text. `board.edited` now returns the original bytes when any step fails. Compare the revision again before saving. |
| Quoted words and comments | The editor can add a separate override or refuse a change. With one space before the bars, a `glideboard` label can gain words where the old caller showed none. With a tab, no space or two spaces, the earlier label could include the bars and the language name. Check [a line with two readings](#a-line-that-can-be-read-in-two-ways). Show the complete proposed text before accepting `board.escaped_label(text, line)`. The line index starts at zero. Check `local("label")` in each affected scene. An override inside the recovered words can disappear. If both labels were `Pine`, the card still says `Pine`, but the next rename can now change the base. If the scene needs its own label, put that setting on its own line in the scene and check it on a copy. Use a manual review if there is no offer. For example, `$ {size}` can read a variable in a quoted D2 string and appear as literal text in a block. Check the definition and the intended words. Keep the original for undo. |
| An unreadable line | Read **both** original texts with `board.read`. Check `bad` on each one before accepting a comparison. In v0.1.3 the comparison includes only the newer report. A broken arrow in the older file can make its destination look new. Keep both originals until the person has reviewed the affected lines. Later versions [name what could not be read in either text](#what-counts-as-a-difference) ([#206](https://github.com/hmdfrds/glideboard/issues/206)). |
| A repeated scene name | Check that scene names are unique and that a named scene has a nonempty name in **both** texts. With two scenes called `late`, `differs(old, new)` can miss the loss of a card when one scene disappears. Comparing a text with itself through `State.both` can also show a change. Keep the originals and check the scenes separately before replacing a comparison baseline ([#211](https://github.com/hmdfrds/glideboard/issues/211)). |
| A comparison or a scene override | Keep comparisons read-only. Refresh with `State.both` and open a separate `State.of` to edit. A local coordinate makes both drag coordinates local. Check inherited and equal-looking values in other scenes. |
| An embedded drawing | Check the end of a block and the next statement, arrows with multibyte endpoints, and a long connection in each theme. Test [cancellation](#cancellation-and-release) before adopting the pair. |

Give each opened document its own enclosing UI key, even if two files have identical text. Change that key when a replacement should start fresh history within a document. A scene can delete a card and create a different one with the same id and words. The old field history can still reach that card. Deliver `Name` to the field and scene that produced it. A queued message can now address a different owner. For example, adding a local `a.label: Oak` while an inherited label reads `Oak` changes where the next edit goes. A write computed before the override can still succeed against the base. Discard the old request when the document, revision, selection or ownership changes. If saving fails, call `take` with the authoritative source and check the restored scene, selection and owner. If two scenes have the same name, `take` can select the first one. An inherited setting may now be a local one. Ask for a fresh edit in the intended scene.

#### When to keep a board read-only

A clean report alone cannot tell a host that it is safe to save the drawing. Keep the original bytes and show the source for these cases.

- **A [byte order mark](#a-byte-order-mark-before-the-text).** A leading U+FEFF was part of the first name. The new reader removes one file mark. Pass the original text to each entry point. Use `board.without_byte_order_mark(text)` only when inspecting the text yourself. A second U+FEFF is still a letter, even at the start of a name, and `boardsvg` rejects it. For `boardsvg`, keep the file within 65,536 bytes including the mark. Keep the white space before a name. Removing a single nonbreaking space can move a U+FEFF from the name to the start of the file and change its meaning.
  - Check the first card even if there is no other mark. In a marked file containing `a: a` and then `scenarios: { late: { a } }`, choosing `a` in `late` and renaming it used to affect only `late`. Now it can change the base too. Preserve unsaved words separately, discard old requests and undo entries and have the person check the intended scenes again. A matching revision, selected name and label cannot prove the same edit will result.
  - If an earlier edit repeated the mark on a later line, a saved label can now belong to a second card. Check which card owns each link and picture, even when `links()` and `photos()` still list the same files. Look for columns such as `c.top: 3` that could become removable coordinates when their table and their box now have different names. Before removing a mark, check whether another card already has that name. If the two cards are intentional, give one a unique name and update its settings and references in every scene on a copy. Check the result before using Tidy.
- **A narrow editor.** At 320 pixels some controls can be clipped with a card selected. Check that a person can reach Back, the colours and Ask at the intended width before offering the large view. See [#207](https://github.com/hmdfrds/glideboard/issues/207).
- **An arrow beginning with `style`.** Check both ends and the direction. With `b: Bed` on the first line, v0.1.2 shows `style . a -> b: needs`. v0.1.3 omits that arrow without a warning, and draws the reverse direction, `b -> style . a: needs`. The reader on `main` draws both. If the name denotes a card, give it a distinct name on a copy and check every reference ([#173](https://github.com/hmdfrds/glideboard/issues/173#issuecomment-8214703829)).
- **A removal inside a box.** Check each `null` and each card’s parents, including in scenes. If the written path finds a card outside an open box, the reader now keeps the card and reports the line. Resolve [ambiguous paths](#removing-a-card-in-a-box) before using Tidy. Two paths with the same id inside one box can still hide a change even with no report.
- **Removing links in a scene.** The reader can bring back a card when an arrow to it is removed. It can also leave a link at the end of a deleted chain. Compare every scene with the intended cards, connections and directions. The [deletion controls](https://github.com/hmdfrds/glideboard/issues/91#issuecomment-8183020324) show why counting links alone can miss a mistake.
- **Sharing text with another D2 reader.** A label ending in `\` may join the next line to it. v0.1.2 and v0.1.3 write such a label as typed, or `N:\` between quotation marks, which D2 refuses. The reader on `main` [puts it between bars](#words-between-bars) where a place takes them, and leaves the lines that are there already as they are. Check that each following card still exists in the other reader. The [two placements](https://github.com/hmdfrds/glideboard/issues/190#issuecomment-8183031183) show a refusal and a different reading of accepted text. Read the [limits on escapes in names](https://github.com/hmdfrds/glideboard/issues/179) before interpreting `\"`.

Review files written for a different D2 reader in that reader as well. In `'p; b.left: 5; q': Oak`, Glideboard sees a place for `b`. Moving it can change text that belongs to one name in D2. Keep those files read-only until you have converted and checked a copy. See [single quotation marks](https://github.com/hmdfrds/glideboard/issues/170) and [other limits](https://github.com/hmdfrds/glideboard/issues/180).

#### Changes to the caller

**Some callers need source changes.** Blood 0.0.25 exposes declarations without an access modifier. An old `board.Part` literal lacks `last` and `from`. `board.block_at` is gone. `board.cut` now takes a starting offset and can return a range. `Scene.style`, `take`, `arrow` and `need` in the reader are private. Use `board.read`, the returned nodes and `board.applied` instead of constructing parser state or calling the individual passes. The view's `State.take` is a separate operation. See the [caller comparison](https://github.com/hmdfrds/glideboard/issues/174#issuecomment-8178395666) and [API inventory](https://github.com/hmdfrds/glideboard/issues/194).

Use `Node.plain()` for a readable path. `Node.local(key)` tells the editor where to send the edit. For a drag, it groups `left` and `top`. A scene that overrides only `left` reports both as local but still inherits `top`. A base edit of `top` can move that card. Try moving a card straight down in a scene that repeats only `left`. The move now sets both coordinates in that scene. An old move could look identical there and change the base too. Check the base and every scene again after a change.

Compare the actual label, shape, lines and columns. `Node.words()` and `Ask` can fall back to a name for an empty label. For `a: ""` the Name field and the card label stay empty. `Ask.words` and `Node.words()` return `a`. Keep the exact `Node.id` for edits. `Scene.find` resolves a written path. For example, a host can supply two IDs `a` and `"a"` including the marks in the second ID. Looking up `"a"` used to select the second card. Now it selects the first. Compare stored IDs directly before restoring a selection. `Node.said` carries reader state. Its bit values can change. `Shape` derives `Copy` and `Eq`. `Node`, `Edge` and `Scene` derive `Eq`. Equality of the parsed objects cannot establish that two revisions or two open documents are interchangeable.

When drawing a comparison, check `Scene.mark` and `Node.mark` first. A card removed from a retained scene keeps its original content and has `Mark.Gone`. Check which scenes occur in each original by name. If a whole scene came or went, its mark applies to the whole scene even when the cards and arrows have `Mark.Same`. A retained scene whose label changed can also have `Mark.New`. In that case check the cards and arrows individually. For a card matched in both texts, check `Node.before` as well as `was`, `rows` and `column_marks`. The new `board.Body` value defaults to `Nothing`. `Columns` retains the name and value of each old field separately. `Lines` retains the code lines as read and `Words` retains the words of a note. Neither preserves the source spelling. For example, the reader strips the CR from CRLF and can remove a shared indent. Use the original bytes to restore a file.

If a host constructs a `Scene`, put each parent before its children and use valid node indices for parents and edge ends. `Scene.drop` follows `up` to remove descendants and renumbers the surviving edges. In v0.1.2 it used the text of the ID to decide which nodes to remove. A host that puts `b` under `a` keeps `b` on the old version when dropping `a` and loses it on this version. Prefer scenes returned by `board.read`.

The comparison answers a narrower question than a search or an edit. A card with code can change from `a: Oak { shape: code }` to `a: Elm { shape: code }` without a visible name change. `board.differs` returns false. `State.light` and `Ask` still use the new name. Refresh searches and editing fields from the current text.

For `shape: image`, a nonempty `icon` is the card’s picture declaration. When it goes or changes, handle `Picture(path)` in `board.Body`. For a changed file, `rows` also contains the new path with `Mark.New`. Compare the full parsed paths even if both end in `bed.png`. The outer quotes of a quoted path are absent. Treat this as a comparison of the declarations. With `icon: star` the view can draw a symbol even though `photos()` lists `star`. A web address can appear in the comparison and be absent from `photos()`. Neither result grants permission to load the picture. A change to the name alone leaves `before` and `rows` empty. `label` and `was` hold the new and old names. See [what counts as a difference](#what-counts-as-a-difference) before accepting a new comparison baseline.

In the view, `State.placed` caches whether Tidy can write a change. A manually assembled state can hide the button even when a position exists. Use `State.of` to open the document. Passing the same bytes to `take` can preserve that state. `State.refused` identifies a refused edit for display. A host still has to check the returned proposal before it saves.

<details>
<summary>Additional names exposed by Blood 0.0.25</summary>

`Part` also gains defaulted fields `quoted`, `nth`, `bare`, `words`, `to`, `doubt`, `hidden`, `barred` and `pipe`. The unmarked helpers `sign_of`, `Node.says`, `bars`, `one_line`, `behind`, `parts_here`, `filled`, `called`, `State.editable`, `State.placing` and `State.edit_scene` are visible across packages. Use the documented entry points above. The [visibility review](https://github.com/hmdfrds/glideboard/issues/194) tracks which of these names will remain available.

</details>

If adoption fails, stop writing. Restore the previous package pins, lock and matching caller. The v0.1.3 caller uses `board.applied`, which v0.1.2 lacks. Reopen only those originals that passed the isolated old-reader check. Keep failed inputs as raw text. Review newer edits separately before moving them back. The earlier editor can read a label differently, so downgrading the executable alone cannot restore its meaning. Report the failed input and both revisions on [#5](https://github.com/hmdfrds/glideboard/issues/5) using a fictional reproduction.

### Adapt an existing host

1. Pin every direct dependency together. Convert the host's resolved colours, text sizes and motion setting at the boundary. Keep the host in charge of loading any external resources.
2. Forward the exact input, including `Escape` and `Cancel`, to the current board state. An earlier editor test expected the key itself to request `Close`. Test both the route and the effect. On an idle board, handling `Escape` returns `Out.Close`. With a pending drag it cancels without writing.
3. Build the caller with both local packages absent. Check the page and chat view in each theme and exercise interruption, selection and return to the page. Include the lock, caller changes and local-package removal in one application change.

The isolated caller at [`dd6e84b`](https://github.com/hmdfrds/workspace/commit/dd6e84bf7733117fc01f2c9ec1a654031a5613b6) needed the palette mapping and the revised input assertion. Its 84 editor, 42 wiki, 43 chat and 30 sidebar tests passed after adaptation. Workspace later [adopted the pair](https://github.com/hmdfrds/workspace/pull/349). Follow [#5](https://github.com/hmdfrds/glideboard/issues/5) for appearance and physical input checks.

## Embed a board in a Blood application

Create `s` with `boardview.State.of(text)`. Pass `held = boardview.Held { style: boardview.LIGHT.style() }` or use `boardview.DARK.style()`. The host supplies any photographs, nested boards and appearance. Use the same values during layout and drawing.

| Host operation | Call |
|---|---|
| Measure within a width and height limit | `s.high(mut v, wide, tall, held)` returns a height in points. |
| Draw the board | `boardview.small(mut v, s, wide, h, held)` for an inline board or `boardview.large(mut v, s, wide, h, held)` for an interactive view. |
| Deliver a click or other message | `s.on(move msg)` returns `Option<boardview.Out>`. A `Write` contains edits for the host to review against the latest text. |

For a retained board, call `s.grown()` once per event loop turn after handling input. After changing the scene or text, schedule the following turn even when the first call returns `false`. New cards can remain transparent until that next turn. When `grown()` returns `true`, invalidate the scene and redraw. The [scene tests](../pkg/boardview/boardview_tests.blood) cover this sequence. [#95](https://github.com/hmdfrds/glideboard/issues/95) tracks the host integration.

## Pass the same style to layout and drawing

```blood
let s = boardview.State.of(text)
let style = boardview.LIGHT.style()
style.calm = true
let held = boardview.Held { style }
let h = s.high(mut v, wide, tall, held)
boardview.small(mut v, s, wide, h, held)
```

Use this inside a draw function with a `ui.View<boardview.Msg>`. For an ongoing session store `s` in the host and pass it to the view each frame. The [caller fixture](../tools/board_consumer/capture.blood) demonstrates a complete headless draw.

- `Held {}` defaults to the adjusted dark colours, 14-point labels and notes and 13-point small text. `DARK.style()` and `LIGHT.style()` resolve the two palettes. For a host theme pass its **already adjusted** colours directly as `Style.ink`, set `code` and `small` in points and propagate `calm`. Pass `style.ink` to `code_words`. Keep sizes consistent between measurement, layout and nested previews.
- [`Tones`](../pkg/boardview/style.blood) holds 16 RGB values. Map page, raised, side, active, line, quiet, soft, ink, accent, red, green, cyan, pink, yellow, orange and blue by name. The host owns the preference and the scene's motion policy. For reduced motion set `calm` and request `ui.MotionPref.Reduced`.
- Use `s.photos()` and `s.links()` to discover local references. A host must decide which resources it may load. Supply the allowed results via `Held.photos` and `Held.boards`. A picture that holds other cards is drawn as a box without its photo, so that one is not needed. A nested preview stops after one level.

## Route input and review edits

```mermaid
flowchart LR
 A[Latest board text] --> S[State]
 S --> M[Measure and draw]
 M --> I[Input message]
 I --> H[State.on]
 H --> N[Selection or view change]
 H --> E[Write request]
 E --> R[Host checks the current source]
 R -->|Conflict| A
 R -->|Accepted| C[Conditional commit and read back]
 C --> A
```

`s.on(move msg)` can return no outward action, `Open`, `Close`, `Ask`, `Enter` or `Write`. An edit may already be visible in `s.text` before it is saved. Treat `Write` as intent. A host with the required permissions can use `board.edited` on verified current text, then commit conditionally. Text that comes back unchanged says so already, or the edit was refused. `board.applied`, which is newer than v0.1.2, tells the two apart: it gives `.None` for a refusal. Then call `s.take` with the current text, or the view goes on showing a change that was not saved, and tell the person. On a conflict show the latest content and require a fresh decision. Never replace a file with an old copy of `s.text`. [#6](https://github.com/hmdfrds/glideboard/issues/6) tracks a separate window and real concurrent edits.

On the large board one step of the mouse wheel brings it closer by a quarter, or takes it as far away again, and keeps what is under the mouse. That is so on Windows at its default of 3 lines for a step. Another setting makes a step larger or smaller. Two fingers on a touchpad move the board. With Ctrl they bring it closer too. On Windows the two fingers are new after v0.1.3. There they brought the board closer, because Blood 0.0.25 did not tell them from a wheel. A mouse wheel that turns in parts of a step counts as two fingers, for Windows sends the same for both. A slide stays a slide until half a second has passed without one, even if a later part of it is as long as a step.

After v0.1.3 the view sends `Msg.Turn` for both, with the new view and what Blood remembers of the slide. Up to v0.1.3 it sent `Look`, which a host can still send itself. A host that passes every message to `on` changes nothing. One that lists all messages needs a case for `Turn`, and one that lets only some through must let it through too, or the wheel does nothing.

## Letters in names

Names and words can use any letters. `Größe -> Töpfe` joins two cards. The reader of v0.1.2 stops the program on such a name beside an arrow ([#144](https://github.com/hmdfrds/glideboard/issues/144)). v0.1.0 and v0.1.1 have the same code there. They were not run.

To find a sign such as an arrow, the reader goes through the text once and looks only where a letter begins, so a cut never falls inside of one. A search for each arrow sign on its own would walk the text four times and need a rule for which sign comes first.

## Names in quotation marks

A name between quotation marks can have any sign in it except a quotation mark, and a word such as `left` is then a name like any other.

```text
"v1.2": Release
shop: { "East; West": Stall }
shop."East; West" -> "v1.2": sells
```

| Written | `Node.id` | Words on the card |
|---|---|---|
| `Seed bed` or `"Seed bed"` | `Seed bed` | Seed bed |
| `"v1.2"` | `"v1.2"` | v1.2 |
| `v1.2` | `v1.2`, the card `2` in the card `v1` | 2 |
| `shop."East; West"` | `shop."East; West"` | East; West |
| `"style"` | `"style"` | style |

An id is the path of the card in one spelling. A name in it has quotation marks when it holds none itself and a line such as `name.left: 5` would not reach it without them, or when the name is `style`. The card `"steps"` is an exception, and so is `"scenarios"`, in small or capital letters: the id is the name without marks, `steps` or `Steps`, and a line for it outside of every card needs the marks, as in `"steps".left: 5`. An edit writes them. So give an edit the id as `read` returns it, and compare ids as they are. An id can hold spaces and quotation marks, so escape it in a link or a file name. For a person use `Node.words`: the words of the card, or its path without quotation marks when it has none. `Node.plain` is that path alone. `Board.find` takes the id first, then the path without marks, the last name in it and the words. It compares the whole text, without regard to capital letters. So `"Seed bed"` with its marks finds nothing when the id is `Seed bed`. When both `"v1.2"` and `v1.2` are there, `v1.2` finds the second.

- Only the sign `"` counts as a quotation mark. D2 also takes `'`. For D2 a `\` begins an escape, also between marks. Here it is a letter.
- A name stands between marks only when the second one is its last sign. `"Old" and "New" -> pot` joins a card with that whole name.
- In a style and in the brackets of an arrow only settings can stand. So `style: { "fill": red }` and `a -> b: { "label": x }` are reported. Write the word without marks. With a bare `null` behind it there is nothing to report, for D2 takes the setting away before it looks at it.
- For dots, colons and arrows, quotation marks open only where a name begins: at the start, behind a dot or behind an arrow. `5" pipe -> can` is an arrow between two cards.
- An arrow counts before a setting. `style.a -> b` begins at the card `a` in a card `style`, as `b -> style.a` ends there, and `left -> right` joins two cards. D2 0.12.0 refuses all three: "reserved keywords are prohibited in edges" (`d2ir/d2ir.go:2996-3013`). So write `"style".a -> b` in a board that D2 has to read. Any other line that begins with `style.` is still a setting, so the words of that card need the marks here too: `"style".a: Seeds`. In a style and in the brackets of an arrow only settings can stand. An arrow there is an unknown setting: it is left out, and reported only when it begins with a quotation mark, as above. In the brackets of an arrow that also holds for what follows its `style.`.
- `a.left: null` and `a.style.fill: null` change nothing. `a."left": null` takes away the card `left` in `a`.
- For `;`, `{`, `}`, `#` and `|` every quotation mark in the line counts, as before. So one `"` inside a name hides those signs behind it: `19" rack: Rack { a }` is one card with the words `Rack { a }`. Such a line is [reported](#a-line-that-can-be-read-in-two-ways), for D2 reads a box with a card in it.
- White space around a name is no part of it. This holds for all white space that Unicode knows, such as a no-break space, and also around a dot: `bed . left: 5` places the card `bed`. Between quotation marks it stays. In a line without another arrow the line sign `--` still needs an ordinary space on both sides, so `a--b` is one name. Beside another arrow it needs none: `a--b -> c` has three cards, and `"a--b" -> c` has two. Before a remark `#` only white space of ASCII counts, such as a space or a tab, and no no-break space. The name of a scene or a column is no path, so `1. Sow` keeps its space.
- An edit is refused when a `"` inside a name leaves a `;`, `{`, `}` or ` #` outside of the marks. An example is the label `a; b` for the card `5" pipe`. It is also refused for a card such as `Bed "A: north"`, whose name holds a `:` outside of the marks that count. Only a block behind it lets such a name stand. A name that begins with a `"` and has no second one takes no value with a `"` in it or around it. So the card `"b` cannot get the words `Bed: north`, which need marks: the first of them would end the name.
- A card needs a name. `"": x`, `.b: x`, `a.: x` and `a -> ""` are reported, as is a name that ends with a dot, such as `Seeds etc.`

**Decision ([#146](https://github.com/hmdfrds/glideboard/issues/146)).** The id of D2 is a path with quotation marks where they are needed too (v0.12.0, `d2graph/d2graph.go`, `objectID`). It writes `style` bare, where this one keeps the marks, because an edit here is a line of text. Taking the marks off would give `"v1.2"` and the card `2` in `v1` the same id. A list of names as id is clear, but it changes a public type for every caller. Taking the marks off the whole line and repairing the names afterwards cannot work: `"a -> b"` and `a -> b` are the same text then. One function finds dots, colons and arrows outside of quotation marks, and one says which value of which card a line sets. The reader, an edit and Tidy all use them, so they agree. To learn whether a name needs marks, the reader reads a line with it, so there is no second list of special signs.

That asks only this reader. D2 needs the marks in `shop."C#"` and `a."near"` too, where the ids are `shop.C#` and `a.near`. So an edit writes `shop."C#".left: 5`: a name gets marks in the new line when the text writes the name of this very card between marks somewhere. `x.near` stays as it is when only `y."near"` has them. Compared with this, a list of the signs and words of D2 would have to follow each of its versions, and a new public field would show every caller what only the writer needs. A card that is written only without marks gets none, so D2 reads the new line as it reads the old one. The one exception is a `#` in the name.

**A `#` in a name** begins a remark in D2, and here it is a letter. So D2 reads `C#: Cat` as a card `C` without words. An edit leaves such a line as it is, byte for byte, and writes the name between marks:

```text
C#: Cat
"C#".left: 7
```

| | Before the edit | After it |
|---|---|---|
| This reader | One card, `C#`, with the words Cat | The same card, with its place |
| D2 0.12.0 | A card `C` | The card `C`, and a card `C#` |

The next edit changes only the second line, and Tidy takes it away again. **Decision ([#163](https://github.com/hmdfrds/glideboard/issues/163)).** Without marks the whole new line would be a remark for D2, and the next edit would have to write over a remark or add line after line. Refusing it would leave every card such as `C#` where it is. A name with a `"` in it and a `#` that begins a remark for D2, as `6" C#`, cannot be written so that D2 reads it as this card. Its edits are refused, and the view says so ([#179](https://github.com/hmdfrds/glideboard/issues/179)). Write such a name in another way, or edit the text. A name between apostrophes, as `'C#'`, is a string for D2, so it needs no marks and gets none. Here the apostrophes are a part of the name.

**Decision ([#186](https://github.com/hmdfrds/glideboard/issues/186)).** The trial that tells whether a name needs marks was made again for most lines that name a card, and each function cut the same names again. Three changes keep the results and spare that work:

- The names of a statement are cut once and handed on, and the spelling of each is found once in a lookup.
- A name without a `"` is first looked for among the ids as it is written. With a `"` that would be wrong. In `5"."p { "a.#.c" }` and then `5"."p."a.#.c": null` the marks pair in another way in the second line, and the card would be lost. Only the reader looks this way, for it wrote every id itself. The public `Scene.find` takes the path as it is written and always finds its spelling first, because another program can fill in a `Scene` with other ids.
- The search for a sign takes a short way up to the first quotation mark, and the cut of white space around a name does when the name begins and ends with a visible sign of ASCII.

Seven combinations were compared by a rule that was written before the first number: the simplest one within 10 % of the fastest, and none that is slower than before on one of 18 boards. On the ten boards with places, the update of the view after a letter typed into a label takes 0.43 of the time before, without the drawing, as the median of the ratios, and 0.46 when the seven ran in the reverse order. On 201 placed cards the median was 8.7 ms before and 3.5 ms with the chosen one, and in the second run 8.2 ms and 3.6 ms, on one core of a PC with Windows x64. [The first run](https://github.com/hmdfrds/glideboard/issues/186#issuecomment-8174909694) and [the second one](https://github.com/hmdfrds/glideboard/issues/186#issuecomment-8174988780) show all seven. After the review the search for a sign was made shorter, and [a comparison of its own](https://github.com/hmdfrds/glideboard/issues/186#issuecomment-8175801008) confirmed that reader against the one before #186: 0.48 on the ten boards, 8.2 ms and 4.3 ms on 201 placed cards, and no board slower in this step. A table that keeps the spelling of each name for one reading was slower on a board of names with a single mark in both runs. [Only leaving the trial out](https://github.com/hmdfrds/glideboard/issues/186#issuecomment-8173732492) took 5.5 ms on the 201 cards, and 19 of the 95 tests of the reader failed. Each lookup still walks over the ids of all cards. An index of them ([#7](https://github.com/hmdfrds/glideboard/issues/7)) would change what a lookup costs, and then the ways have to be compared again.

## Removing a card in a box

Inside a box, `bud: null` removes `bud` and everything in it. The card must lie in every box open at that line. If the reader finds the same id outside one of them, it keeps the card and reports the line. A name it does not find still does nothing.

A quotation mark within a name can make two paths give the same id. Here the `b"` in the box gives the id of the card on the first line, which lies outside it.

```text
5"."p.b"
5"."p {
label: Pine
child: Seed
b": null
label: X
}
```

The fifth line is reported. The card on the first line stays, the box says X and its child says Seed. Give the cards distinct names before editing. Recheck references, settings and scenes on a copy. The reader leaves the text as written. Other uses of these names can still refer to the same card ([#179](https://github.com/hmdfrds/glideboard/issues/179)).

**Decision ([#213](https://github.com/hmdfrds/glideboard/issues/213)).** Removing that outside card could move the box to an earlier position and put X on its child. Updating the positions of the open boxes would put X in the right place but still lose the outside card. Checking only the innermost box would miss [a matching parent in a different outer box](https://github.com/hmdfrds/glideboard/issues/213#issuecomment-8214705472). Instead the reader follows the card’s parents once, looking for each open box from inside out. It can pass over a level named by a dotted path. A parent always comes before its children, so a removal that passes this check keeps every open box in place.

A later name can hide the effect of a removal. Suppose a line like `bed.bud.left: 7` first makes a card and a box below it removes that card. The last line can make it again. The last picture alone cannot tell whether the removal still worked. A warning can also move from one removal to the next on the same line.

Inside a card, the reader checks each potential removal in reading order. A bare `null` can be part of another statement such as a table entry, have no card to remove, find one outside an open box or remove a card. Tidy, a change of a value and the offer for an escaped label compare these outcomes when they read the proposed text again. Tidy can keep the bare name of a card a group tried to remove, even if that card is gone in the end. If neither form of Tidy preserves the outcomes, the text stays as it was.

**Limit.** When two paths in the same box have the same printed id, both readings can remove a card inside that box and give the same final board. This check cannot tell whether the removed card had the same intermediate parents or children. Use distinct names first ([#179](https://github.com/hmdfrds/glideboard/issues/179)). [Arrow deletion](https://github.com/hmdfrds/glideboard/issues/91) has its own rules.

## Words between bars

The words of a card can hold every sign when they stand between bars, with `glideboard` as the language:

```text
a.label: |glideboard 5"; 6"; 7" |
b: Bud
```

Card `a` says `5"; 6"; 7"`. The editor writes this form by itself when plain words and words in quotation marks would not come back the same, here or in D2. A person seldom has to.

- It counts only for the setting `label` of a card: `a.label: …` or `a: { label: … }`. In every other place it is a block like any other.
- It counts only where D2 surely has this block as the value of the same statement. In `'p; b.label: |glideboard Bud |; q': Oak` D2 has one name, so the card `b` gets no words. The same holds inside of a comment between `"""`, an array or a block with other bars that began in a line above. Such a line is not reported. An edit leaves it as it is and adds a line below.
- Where this reader cannot follow D2, the line is reported and stays too: behind a `\`, a variable `${…}`, an import, a string with other words behind it, or an array that holds a box, a block, an import, a variable, a remark or a `\`, and in the line below one that ends with a `\`.
- Some of these turn off every line below, to the end of the file: when a comment, a block or an array may have begun there, when one has no end, or when this reader cannot follow it to its end. So `a: [@x]` does. Each line below that has words between bars is reported then.
- Otherwise a line of its own counts, unless its name begins a remark, as in `C#.label: …`, begins with a `|` or `@`, holds a `\`, or has a quotation mark behind a `<` or `*`.
- One space stands behind `glideboard` and one before the closing bars. All other white space belongs to the words. D2 leaves out the white space at both ends.
- Words with a bar in them stand between more bars: `a.label: ||glideboard x | y ||`.
- The first closing bars end the words, and no more of them may follow in the line. A `;`, `}` or remark may.
- A block that names `glideboard` as the label of a card in another form, such as `|glideboard Bud|`, gives no words and is reported.

**Decision ([#163](https://github.com/hmdfrds/glideboard/issues/163)).** D2 has `\"` inside of quotation marks for this. Here a `\` has always been a letter, so boards hold `"C:\"` and `"6\" Pot; b: Bud"`, and no reader can tell which of the two their writers meant. Reading `\"` as D2 does would change such boards without a word. A flag of the host or a mark at the top of the file would give the same bytes two meanings, or lose them when a part is copied. The language of a block says it for this one value. D2 takes any language, but it draws such words as code.

v0.1.2 shows a label between bars as an empty one when nothing else stands in its line, and its text stays. Beside another statement cards can go missing there. `b: Oak; a.label: |glideboard 6"; x |` is one card for it, with the name `b: Oak; a`, and nothing is reported. In `a.label: |glideboard 6"; x |; b: Oak` the block does not end for it, so it takes the lines below as well, up to the next one that begins with a bar. It knows a block only behind a `:` and exactly one space. In `a.label:|glideboard Bud |`, and with two spaces or a tab there, it shows the bars and the language as words: `|glideboard Bud |`. So take the new release in every program that shows or edits the same boards before a person types such words.

**An edit writes a label so that D2 reads the same words** ([#190](https://github.com/hmdfrds/glideboard/issues/190)). This reader gives every label back exactly, and takes the first form in this table that D2 0.12.0 reads alike:

| Label | Written | Why D2 needs it |
|---|---|---|
| `Oak`, `Tom's`, `6" Pot` | As typed | |
| `[spare]`, `@shed`, `...@shed`, `'til May`, `'May'` | `"[spare]"` | A list, an import or a string would begin |
| `suspend` and `unsuspend` in any case, also with a long s (`ſ`), `True`, `FALSE` | `"suspend"` | A word with a meaning. `True` would become `true`. `true` itself stays as typed |
| `Oak` with a no-break space at an end | Between quotation marks | The white space would be lost |
| `Shelf\`, `N:\pots`, `${size}` | `\|glideboard Shelf\ \|` | A `\` takes the next sign with it, also the end of the line: the next card would belong to the words. `${` begins a variable. Both also between quotation marks |

When the best place has no room for bars, as in `a.label: Oak; b: Bud`, the edit goes on a line below. Some words stay different for D2, for no form that both readers read alike keeps them:

- `${size}` between bars, when the board has that variable: D2 puts in its value.
- `\${user_name}` between bars: D2 writes the signs of such a name as numbers, `&#95;` for `_`. `\${size}` stays.
- White space at the start or the end of words that need bars. Words that hold a `"` and have a no-break space at an end lose it in D2 with and without bars. An edit writes them between bars.
- Words that need bars, where no place takes them: words with a `\` or a `${`, and words that hold a `"` and begin with `'`, `[`, `@` or `...@`. For example, no place takes bars behind a name with one `"` or with a `\`, as in `6" pot.label: Oak`, or where the lines above leave open what D2 reads, as below `a: [@x]`. There the words are written without bars, or the edit is refused. D2 then leaves out the `\` at their end, but keeps the next card, as the next part says. Give such a card a name without these signs, or other words.
- D2 refuses the whole board, with a message, when such words without bars make no sense to it:
  - `a;\` and other words that this reader needs quotation marks for, because D2 takes the `\"` at their end for a letter. `N:\` is written without marks.
  - A `\` alone, because it leaves no value.
  - `[x\`, `'x\` or `@x\`, because a list, a string or an import begins, and `"${x}"` when the board has no such variable.
- A `\` in a colour, for only a label has bars. D2 refuses a colour that it does not know.

**Decision.** Quotation marks for all such words do not help a `\` or a `${`. Bars for all of them would draw more labels as code in D2 and show them as empty cards in v0.1.2. So bars are the last choice.

**A `\` before the end of a statement.** For D2 it takes the next sign along, also a `;` or the end of the line. The next statement then belongs to the same words: `a: Shelf\` with `b: Bud` below it is one card, which says `Shelfb: Bud`. White space or an empty line behind the `\` keeps the two apart. For this reader each line stands by itself.

| What the editor does | Before [#219](https://github.com/hmdfrds/glideboard/issues/219), in D2 | Now |
|---|---|---|
| Writes words that end with a `\` and get no bars, as `6" pot.label: Shelf\` | The next card was lost | A space behind the `\`. This reader takes it off again |
| Puts a new line below `a: Shelf\` | `a` said `Shelfb.left: 7`, and `b` had no place. That also happened where an empty line had kept the two apart | An empty line between them |
| Adds a statement between the brackets of `{ a: x\ }` | The space was lost, and the words of `a` went on | The space stays, as in `{ a: x\ ; b.left: 7 }` |
| Changes the value of `b.left: 5` right below `a: Shelf\`, or of `b` in `a.label: x\; b.label: Bud` | The new value went into the words of `a`, as `Shelfb.left: 7`, and `b` did not get it | The old statement stays, and a new one sets the value. `a` keeps its words, and `b` gets its value |
| Takes a place away below `a: x\` (Tidy) | The card below it was lost. As the last line D2 refused the whole board | An empty line keeps the two apart, or the one that is there. The last line keeps its end |

**Decision.** A statement that an edit writes, and one that comes next when a line goes, stays apart from its neighbours. So no edit joins two statements for D2, and no edit is refused for it. Behind the empty line bars count again, so some labels are written now that were refused, as `6"; x` below `a: Shelf\`. A report of each such line would take the SVG export away from boards that this reader shows well. A refusal would stop edits that work here. One more command would mend a few old lines.

An edit does not mend words that D2 has joined already, for nobody but the author knows whether they were meant to go on. So a value there is written over only when no other place counts. Otherwise the text then has two lines for one value. The last one counts here, and later edits change that one. An edit back to the old value leaves the second line, so keep the old text for undo. Tidy takes the new place away, and where the old one stands beside another statement, that one counts again. To part such words by hand, put a space behind the `\`, or write the words between bars. Typing the same words again does not do it, for then nothing changes. Three edits part them on the way: a new line that has to stand between the two, as before `steps:`, other words for `a` itself, and Tidy, which takes the joined place out of the words. When that line is the first one that names its card, Tidy keeps the name, below an empty line. A line that is no place stays joined, as `b: Bud` below `a: x\`: D2 has that card only while a new line gives it a place.

With `\r\n` D2 does not join the lines. A new line gets its empty line there too, because an editor or Git may change the line ends later. A value below such a line is written in its place. A space behind own words stays when other words take their place. A program that removes white space at the ends of lines joins the two again. In a line such as `a: C:\pots # note\` this reader does not follow D2 behind the first `\`, so it takes the last one for a part of the words. The same holds for a `#` in a line that D2 has joined to the one above. A value below it gets a new line, or an empty line stands there without need. Neither harms anything.

**Between bars D2 keeps the words and changes the look.** A block with a language is code for D2 0.12.0 (`d2compiler/compile.go:2962`, `d2renderers/d2svg/d2svg.go:2069`). So it draws the words as code, and a card without a `shape` of its own becomes a code box. With `a.shape: rectangle` the card keeps its box, and the words are still drawn as code. This editor writes bars only for words that need them, and for the words with a no-break space named above. That can also be one step on the way: `6" ` while somebody types `6" Pot`. The next step writes plain words again. Bars that a person writes, or an accepted [offer](#a-line-that-can-be-read-in-two-ways), stay. D2 0.12.0 draws every label that the tests of [#190](https://github.com/hmdfrds/glideboard/issues/190) write between bars as code, with the same words. The shape of the card was read in its source and not checked in a drawing.

**Before you take this release**, look for boards that hold this form already. In v0.1.2 such a card had no words when nothing else stood in the line, or with other white space than one space behind the `:` the bars and the language too. Now they have the words between the bars, and a search can find them:

```sh
BAR='(\||\\u007[cC]|\\u\{0*7[cC]\}|\\x7[cC]|&#(124|[xX]7[cC]);|&(vert|verbar|VerticalLine);|%7[cC])'
GAP='([[:space:]]|\\[tfr]|\\u00(09|20)|%(09|20))*'
END='([[:space:]]|\\|\||&|%|["'"'"'`]|$)'
git grep -InE "$BAR${GAP}glideboard$END" -- ':/'
```

Check for errors before interpreting an empty result. This search covers tracked text. [Git’s `-I` option](https://git-scm.com/docs/git-grep) skips files it considers binary. For each line, decide whether the card shall show these words. If not, give the block another language. When the bars themselves were the words, as in `a.label:|glideboard Bud |`, quotation marks keep them: `a.label: "|glideboard Bud |"`. Try it on a copy first. The search finds that line as well. Where a program writes boards, look for a language that is put in at run time too:

```sh
git grep -InE "[\"'\`]glideboard([[:space:]\"'\`]|\\\\)" -- ':/'
git grep -InE "$BAR(\\\$|\{|%[sv]|[\"'\`][[:space:]]*[+.,&])" -- ':/'
```

The last one also finds ordinary text with a bar in it, so read its lines. No search sees a language that comes from a setting or a database, untracked files or boards elsewhere. For such boards compare the words of every card in the old and in the new release.

These searches do not find a second change: a line that [can be read in two ways](#a-line-that-can-be-read-in-two-ways) is reported now, and `boardsvg` gives no picture of a board with a report. So read each board with both releases and compare `board.read(text).bad`.

## A line that can be read in two ways

`a.label: 6" Pot; b: Bud` is one card for this reader, which counts every `"` of the line, and two cards for D2. A person can mean either. So the reading stays what it was, and the line is reported: "a quotation mark leaves open where these words end". This holds when words with a `"`, or words that begin with a `'`, hide a `;`, `{` or `}`, when a string of D2 ends in another place, or when `\"` stands in one, as in `"6\" Pot"`. Only what stands before a remark counts, for D2 reads nothing behind it: `a: Oak # was "Elm; Ash"` is not reported. When this reader cannot be sure of the remark, the line is reported all the same: behind a `\`, a variable `${…}` or an import, a block or an array without an end in this line, an array that holds a box, a block, an import, a variable, a remark or a `\`, a string without an end or with other words behind it, as in `"6" x`, a bar that begins a name, a mark or a bar in a name behind a `<` or `*`, and behind the first `#` right in a web address without quotation marks, as in `https://x.example/#z`, unless white space and then another sign than `#` follow it. It looks at one line only. So a `#` in a string that goes on from the line above, behind a `\` at its end, can pass for a remark. A `"` that hides nothing is a letter: `6" Pot` is not reported. Neither is a name without words, as `6" a; b`, which is one card here and two in D2 ([#179](https://github.com/hmdfrds/glideboard/issues/179)).

No edit and no Tidy changes such a line. An edit adds a line behind it, and the next edit changes that one. To end the report, write the words between bars or put the second statement on a line of its own.

**An offer for `\"`.** `pipe: "6\" Pot; long"; can` has the words `6" Pot; long` in D2. `board.escaped_label(text, line)` gives the whole text with that one statement written so, and every other byte as it was. Lines count from 0, as in `Board.bad`:

```text
pipe.label: |glideboard 6" Pot; long |; can
```

It saves nothing. The same signs can also be two cards that an earlier version of the editor wrote, as in `a.label: "6\" Pot; b.label: Bud"`. So show a person the original, the difference and a preview. Compare the text again before you save it, and keep the old one for undo. Labels that stand inside of the words today go with the offer, here that of `b`. Nothing else changes: no place, colour, arrow or other card. The one card that goes is there only because this reader cut the line inside of the words, here `long"; can`. What follows the words can be a statement only from then on. It may name a card or give it words, as `can` here, and that card then stands on the board. It is cut as this reader cuts every line: `'p; d; q'` are three cards here and one name for D2. For this reader `b.near` is a card too, so it comes to the board, though it is a setting for D2. In the same way `a.tooltip: "6\" x; y"` is a card here, and D2 refuses the label that an offer gives it. The preview shows such a card. There is no offer when another setting stands inside of the words, when one behind them would begin to count, as `b.link: …`, when what follows them would change another card, when a bracket would move, for a `\` before another sign, for a variable `${…}`, also with white space behind the `$`, for a statement that is no label of a card, for a name that holds an arrow, a pattern or an escape for D2, as `a--b`, `a < b`, `a*` or `a\`, and in a remark of D2 or something else that began above. The line can still be reported after the offer, when another statement in it is open too. `None` means that there is no safe automatic offer, not that D2 cannot read the line. Keep the original, show the report of the line, and let the person edit it by hand. A reason as a typed value is a matter of [#97](https://github.com/hmdfrds/glideboard/issues/97).

**What stands behind a remark of D2** is protected in the same way, but not reported. In `a: Oak # keep; b.label: Bud` this reader sees `b`, and for D2 all of it from the `#` on is a remark. The board reads as it did ([#180](https://github.com/hmdfrds/glideboard/issues/180)). An edit of `b` adds `b.label: …` below, and words between bars do not count there. A line with a `#` in words between apostrophes, as `a: 'x # y'; b: Bud`, is left alone too, though D2 has no remark there. The new line below says the value, and the old one stays byte for byte. The same holds behind a web address with a `#`, as in `a.link: https://x.example/y#z; b: Bud`. In the link of a card that `#` is a letter for D2, but below `vars` or in `classes` it begins a remark, and which of them is open can hang on every line above. So write such an address between quotation marks, or in a line of its own, and what stands beside it can be changed in its place. Where D2 cuts the line in another way than this reader, all this holds only when the remark [is sure](#a-line-that-can-be-read-in-two-ways). In `'p; b.left: 5; q': Oak` D2 has one name and no remark, and a change of `b` is still written into that name ([#180](https://github.com/hmdfrds/glideboard/issues/180)).

The scene of such a line can end on it, as in `later: { a: Oak # keep }` or `later: { a.link: https://x.example/y#z; a: Oak }`. Then no place is left for a new line, and an edit that needs one is refused. A value that stands in another line of the scene can still be changed there.

## A byte order mark before the text

Some editors write the sign U+FEFF, the bytes `EF BB BF`, before a text. Before a board it is a sign of the file and no letter of the first name. `read`, `applied`, `edited`, `placed` and `escaped_label` take it off, and a text that `applied`, `edited` or `escaped_label` gives back begins with it again. Line numbers do not change. `boardsvg` draws the same picture with and without it, and counts its three bytes in the limit on the size of a file. A second one, or one further in the text, is a letter as before, and `boardsvg` refuses it as a control character. A program that looks at the text itself can take the mark off with `board.without_byte_order_mark`. Give the other functions the text as the file has it: `board.read(board.without_byte_order_mark(text))` would take off a second one too, and that is a letter.

**Decision ([#164](https://github.com/hmdfrds/glideboard/issues/164)).** Two other ways were tried on a port of the reader. When the reader only begins behind the mark, as `glide` does, Tidy takes the mark away with the first line, and a new line before the scenes lands at the end. Refusing the file is honest, but it sends a person to look for another editor. `glide` can begin behind the mark because it gives byte places of the file. A board gives only lines.

D2 0.12.0 looks for the mark of UTF-16 only (`d2parser/parse.go`). By its source it takes the one of UTF-8 for a letter of the first name. So save a board without the mark when D2 has to read it too.

**Before you take this release**, look at each board with a mark, for v0.1.2 has the mark as a letter of the first word. A change of the reading is not reported as such. This search in Bash names each U+FEFF of the text files with its file, line and byte:

```sh
git grep --no-color -Ino --column -F $'\xEF\xBB\xBF' -- ':/'
```

- **Line 1, byte 1** is the mark of the file. What stands behind it means now what it means without the mark. When it is no card, v0.1.2 made one of it: of a remark `# keep`, of `title: Shed`, of `scenarios: { … }`, of a setting such as `vars`, and of an empty line. These cards are gone, and the title, the scenes or the setting count. Other lines that name the first card without it are about that card now. In `<U+FEFF>a: One` with `scenarios: { late: { a } }` below, v0.1.2 has two cards. The `a` in `late` belongs to that scene alone, and a new name for it stays there. Now it is the card from outside, says One, and a new name for it in the view [changes all scenes](#which-scene-an-edit-changes) that do not say their own.
- **Every other place** is a letter, as before. An edit of the first card in v0.1.2 wrote such a line: `<U+FEFF>seed.left: 40`. Now it is about another card, so `seed` loses the place and a second card stands on the board. When the line comes from such an edit, take this one sign out in a copy of the file, and `seed` has its place again. Take the whole line out when nothing but the sign was the name, as in `<U+FEFF>.left: 40`, or when the first line names no card now: without the sign, `<U+FEFF>title.left: 40` would make a card `title`. The sign can also be meant, in a name, in the words of a note or in a remark. Then leave it.
- **Did v0.1.2 have both cards**, one with the sign and one without, as in `<U+FEFF>seed: Oak`, then `seed: Pine`? Then both names mean one card now, and taking a sign out joins what is left of the two. When both cards are wanted, give one of them a name of its own first, in every line that means it.

Compare the cards of both releases before the next edit or Tidy. The two readings can differ in which card a line means, in which scene it counts, and whether it is a place or the column of a table. An id of the first card that a program has kept holds the sign too. The search sees tracked files of this repository only, without those that git takes for binary, and no board that comes from elsewhere at run time.

## Where scenes begin

A scene is a changed copy of the board. `scenarios` and `steps`, in any case, begin scenes only outside of every card, and there they do nothing else. In a card they are names like any other.

```text
pipeline: {
  steps: Check { retry }
}
steps: {
  later: { pipeline.steps: Release }
}
```

This board has one scene besides the first view. In it the card `pipeline.steps` says Release and still holds `retry`.

| Place | Reading of `steps` |
|---|---|
| Outside of every card, with brackets | Each entry in the brackets is a scene |
| Outside of every card in any other way: `steps.later: { … }`, `steps.left: 5`, `steps: Words`, `a -> steps` | Left out and reported |
| Between quotation marks, as `"steps"` | A card |
| In a card | A card, as `pipeline.steps` above |
| In a table | A column |
| In the brackets of an arrow | Left out, like other unknown words there |
| Directly in a scene | Left out and reported |

Write the brackets: `steps: { later: { … } }`. For D2 0.12.0 `steps.later: { … }` is the same scene, and `Steps` the same word. v0.1.2 and v0.1.3 make cards of both, so a scene is lost there and nobody is told. Now `Steps: { … }` begins scenes, and the dotted form is reported with the form that works ([#155](https://github.com/hmdfrds/glideboard/issues/155)). An edit leaves a reported statement as it is.

**Before you take this release**, look at the boards that v0.1.2 or v0.1.3 has shown. There `steps.left: 5`, `a -> steps` and `Steps: Check` made a card outside of every card. Now the whole statement is left out, and with it goes everything that only this statement names. In `pot -> pan -> steps` that is also the card `pan` and the arrow from `pot` to it. `boardsvg` gives no picture of a board with a reported line. That is so too where v0.1.3 left out the word without a report: `steps: Words`, `steps` alone, and `steps` without brackets directly in a scene. Two steps find such boards:

1. Read each board with the new release. `board.read(text).bad` names every line with such a use, but not the one with brackets.
2. `Steps: { retry }` was the card `Steps` with `retry` in it, and is the scene `retry` now. That is not reported. Neither is a note or code with brackets behind its last bar, as `Steps: |md … | { … }`. This search in Bash names each line where one of the two words has brackets or a block, in small letters too. Those where the word alone, in small letters, stands before the brackets were scenes in v0.1.2, also in a card and in a scene. In v0.1.3 only those outside of every card and scene still were:

```sh
git grep -InEi '(^|\\[nrt]|[^[:alnum:]_.])(steps|scenarios)[[:space:]]*(\{|:[^{]*(\{|\|))' -- ':/'
```

When the card was meant, put quotation marks around its name in every line outside of cards and in the scenes: `"Steps": { retry }`, `a -> "Steps"`, `"Steps".left: 5`. Its id is `Steps`, as before, so a program that has kept the id finds the card again. The search sees tracked files of this repository only, and no board that comes from elsewhere at run time.

**What was compared** ([#155](https://github.com/hmdfrds/glideboard/issues/155)). The D2 column was drawn with the official D2 0.12.0, and the places in its source say why.

| Written outside of every card | D2 | Here |
|---|---|---|
| `Steps: { later: { … } }` | The scene `later`. An unquoted word counts in any case (`d2ast/keywords.go:12-21`) | The same |
| `steps.later: { … }` | The scene `later` (`d2ir/compile.go:1350-1362`) | Reported |
| `steps.left: 5` | A scene with the name `left` and no card, which is not drawn (`d2compiler/compile.go:347`, `490-493`) | Reported |
| `steps: Words` | Passed over (`d2compiler/compile.go:476-479`) | Reported, for v0.1.2 and v0.1.3 made a card of `Steps: Words` |
| `a -> steps` | Error: an arrow with this word alone (`d2ir/compile_test.go:383-389`) | Reported |
| `steps.a -> steps.b` | Error: an arrow between two scenes (`d2ir/compile_test.go:376-382`) | Reported |

**Why the dotted form is not read.** `steps.later.a: One` and `steps.later.b: Two` name one scene twice, so scenes of one name would have to be joined. Here they would be two scenes of one name, and an edit in one of those is refused ([#211](https://github.com/hmdfrds/glideboard/issues/211)). That also holds for `steps: { late: … }` with `Steps: { late: … }` below it. Reading the form without that would show scenes that no edit can reach. Reconsider this when boards with the dotted form turn up.

Not the same as in D2: the name of a scene can hold a dot here. `steps: { 1. Sow: { can } }` is the scene `1. Sow`, and in D2 the scene `1` with a card `Sow`. `"1. Sow"` is one scene in both. `layers` has no meaning here and makes a card.

[D2 0.12.0](https://github.com/terrastruct/d2/blob/v0.12.0/d2compiler/nested_board_names_test.go) reads the words in a card the same way. It also has scenes in scenes, and there a step builds on the step before. Here every scene, also a step, starts from the text outside of the scenes. So a scene in a scene cannot be shown.

If a card has no closing bracket, `scenarios` or `steps` below it lie in that card. Scenes above it stay scenes. The missing bracket is reported.

Two other ways were compared for [#147](https://github.com/hmdfrds/glideboard/issues/147). Leaving the words out of a card with a report would lose cards that D2 shows. v0.1.2 reads them as scenes of the whole board. When such a scene takes a card away, the text behind it can reach a wrong card or stop the program. Reconsider the rule if a scene has to start from another scene.

## Text behind a block

A block is one value: a note in `|md`, or code such as `|js`. A longer block ends at the first line that begins with a bar. The rest of that line is read like any other text of a board. Both trays below end before Leaf, so Leaf stands outside.

With the bracket on its own line:

```text
tray: {
  note: |md
    Seeds
  |
}
leaf: Leaf
```

With the bracket behind the bar:

```text
tray: {
  note: |md
    Seeds
  | }
leaf: Leaf
```

```mermaid
flowchart LR
 E["The bar that ends a block"] --> N{"What follows?"}
 N -->|"Nothing or a remark"| L["Next line"]
 N -->|"A closing bracket"| C["The box around the block ends"]
 N -->|"An opening bracket"| O["Settings of the block's box"]
 N -->|"A semicolon"| S["The next statement"]
 N -->|"Other words"| B["Reported and left out"]
```

| Text | Reading |
|---|---|
| `\| }` | Ends the block and the box around it. |
| `\| { style.fill: green }` | Colours the note. |
| `\|; pot: Pot` | Adds a second card. |
| `\| pot: Pot }` | Reports the line and leaves Pot out. The bracket still closes the box, unless it stands in quotes or in a remark. |
| `note: \|md Seeds \| }` | A block in one line. When something follows it, that line may hold no other bar, not even in quotes or a remark. |
| `code: \|rust v.map(\|x\| x) \|` | At the end of its line a block may hold any bars. |
| `\|\|md` … `\|\|` | Two bars end at two bars, so lines inside may begin with one bar, as a Markdown table does. |

Put `;` before a further statement on the same line, and a second block on a line of its own. In `note: |md Seeds | pot: Pot` the bar ends nothing, so the block goes on to the next line that begins with a bar. The first line of a longer block is read the same way. In `list: |sh cat x | # all` the block ends at the second bar without a report. Write the code on the lines below its language. A bar inside a value, as in `title: Smile :|`, is a letter.

In a line that ends a block, an edit changes only the one statement that sets the value, and Tidy leaves the line. An edit can add a setting on that line, in front of the closing bracket of the scene it changes. Next to a block of one line, that setting gets a line of its own. A change of all scenes goes on a new line right before the scenes when a box or a block from above ends on the line where they begin. The words of a block stay as they are, except for a label [between bars](#words-between-bars). A block without its closing bar is reported. Close it first, because a line added at the end of the text would become part of it.

### Why one reading of the line

[#92](https://github.com/hmdfrds/glideboard/issues/92) began with a lost bracket. The reader dropped everything behind the closing bar, so Leaf moved into the tray. Three ways were compared on that example.

| Choice | Result |
|---|---|
| Look only for a closing bracket behind the bar | Repairs the example. The next statement, a remark and an opening bracket would each need another exception. |
| Accept brackets, report everything behind a semicolon | Safe for edits. Rejects text that D2 accepts. |
| **Cut the rest of the line with the same function as every other line** | One rule for remarks, brackets, names and the next block. Edits must know which lines end a block. |

The third follows [D2 0.12.0](https://github.com/terrastruct/d2/blob/v0.12.0/d2parser/parse.go). There a block is an ordinary value, and a new line, `;`, `}` or `#` may follow any value. Other text is reported.

These differences from D2 stay:

- D2 ends a block at the first closing bar, also in the middle of a line. This reader keeps `|js x || y |` and `|rust v.map(|x| { x + 1 }) |` whole, as it did before.
- Behind unreadable words, `{` still opens the block's box here, so that each bracket has its pair.
- D2 also allows other signs beside the bar, as in a bar with a backtick. This reader knows bars only.
- A block needs its language. D2 takes a bare bar for `md`. This reader leaves the words of such a block out without a report, as before. Words behind the language of a longer block are lost too.

Reconsider the choice if boards have to be exchanged with D2 in both directions.

## Many arrows in one picture

No arrow loses its end to a full canvas, however many columns it passes. A canvas of Blood keeps 256 strokes and drops the rest without a word. Up to v0.1.2 a long arrow could lose its end in the view. The SVG export, which came later, refused a board that lost strokes at its own size.

Three arrows share a canvas. When the next curve does not fit any more, it begins another canvas, also in the middle of an arrow. A board whose groups of three all fit is painted in the same canvases and in the same order as before.

**Decision ([#151](https://github.com/hmdfrds/glideboard/issues/151)).** The view paints each curve on a spare canvas first and asks Blood how many strokes it became.

| Way | Large view, 13 cards in a row, three long arrows | Boards that fitted before |
|---|---|---|
| Three arrows for each canvas, as in v0.1.2 | 164 strokes lost | – |
| 16 curves for each canvas, the documented most of 16 strokes each | None lost, 9 canvases by a model, not run | A group of more than 16 curves is parted even when it fits |
| One canvas for each arrow or each curve | One arrow alone can need more than 256 strokes. For each curve: none lost | A tip can change places with a line of its group that it crosses |
| **Count on a spare canvas** | None lost, 6 canvases | Unchanged |

The tips of a group are all painted in its first canvas. There they lie under every line of the group, also when the group is parted. Blood would lay a tip in a later canvas over the lines of the earlier ones.

Two limits stay.

- **The whole window.** The Windows host keeps 4,096 strokes of a frame and drops the later ones without a word ([#153](https://github.com/hmdfrds/glideboard/issues/153)). Strokes that a full canvas dropped before now count there too, so a very large board can lose other strokes than before.
- **Time.** Each curve is worked out twice whenever the view is built. Reconsider the choice if that time matters on a large board. The next way to try is one canvas node for each group that Blood fills in several portions (`canvas_begin` and `canvas_finish`). By its source it needs no counting and keeps the tips below the lines, but it has not been tried. It was not chosen because Blood documents several canvases for this case and uses those two functions only inside its own ones.

## Cancellation and release

An interrupted drag must leave the selection, document and original camera intact. Send `Msg.Cancel` for a lost pointer. Send `Msg.Escape` for the key, even if no new frame has appeared since the press. The state decides whether to cancel the grab, clear a selection or close the view. A successful release after moving a card sends one `Write` request with both coordinates. There is none when the text says both already or the place cannot be written.

```mermaid
flowchart LR
 P[Press] --> M[Temporary move]
 M --> D[Release] --> W[One write request]
 M --> C[Cancel or Escape] --> Z[No edit]
 M --> S[Source or scene replaced] --> Z
 Z --> L[Ignore the stale release]
```

A cancelled press cannot count toward opening a linked card on the next click. A host forwarding messages unchanged needs no new routing. An exhaustive `Msg` match needs cases for the two added variants. `State.last_click` has an empty default. A host replacing a state should clear any pending gestures. The [routed input tests](../pkg/boardview/cancel_tests.blood) exercise cancellation before and after motion and interruption before redraw. Hardware capture loss without a focus change remains a [desktop check](https://github.com/hmdfrds/glideboard/issues/7).

## Read-only comparisons

`State.both` shows two texts in one picture. No message can change its text or its signs, also none that a host sends without a control. v0.1.2 does not have this rule yet. With that release, a host must not send `Tidy`, `Paint`, `Name` or a `Hold` with a card's name to a comparison.

| Message on a comparison | Result |
|---|---|
| `Tidy`, `Paint`, `Name` | No `Write`. Text, marks and selection stay. |
| A `Hold` with a card's name, then `Pull` and `Drop` | The card stays and nothing is written. A press without a movement chooses it, or lets it go if it was chosen. |
| `Hold`, `Pull` and `Drop` on the ground | The view moves. Before the release, `Cancel` and `Escape` put it back. A press without a movement ends the choice. |
| All others, such as `Scene`, `Look`, `Turn`, `Fit` and `Leave` | As on any board. `Ask` and `Enter` answer too, but the view offers no control for them here. |

In the large view of a comparison, a press on the board is always sent as the ground, also over a card. On every board, a `Hold` with a name that the scene does not have ends the last press and holds nothing.

`State.take` is a call, not a message. The newer text itself changes nothing. Any other text replaces both, and the signs are gone. The board stays read-only in both cases. Make a new state with `State.both` when one of the two texts changes, or with `State.of` to leave the comparison.

### What counts as a difference

A comparison compares what the picture shows. A new place, colour or link is no difference, and neither is a new sign on a card that is no picture. Neither is another shape, as long as both show the same words in the same way: a cylinder and a box with one name, or a `class` and an `sql_table` with the same columns.

| The picture shows | Compared |
|---|---|
| Columns of a table | The name and the value of each column, each on its own, and the order |
| Lines of code | Each line |
| Words of a note | The words. Where a line ends is no difference. A blank line between words is, and so are more spaces between them |
| A picture | The name and the `icon`, each on its own |
| What could not be read | Its words, the reason, and the scene and the cards it stands in. The number of its line is no difference, and neither is the rest of that line, unless the whole line is named |
| Other cards in it | Its name, the `icon` when it is a picture, and each of those cards. Its own columns, lines or words are not seen, so they are not compared |

| Before [#90](https://github.com/hmdfrds/glideboard/issues/90) | Now |
|---|---|
| ![The same comparison without the old columns and the old note.](design/pictures/compare-content-before.png) | ![Harvest is a note with two red columns below its words. Seed store keeps its red column. In Zones one field went and one came. Plan is a table with the red words of its old note below.](design/pictures/compare-content.png) |

*A fictional garden plan beside its older text. Harvest was a table and is a note, Seed store was a table, Plan was a note. In Zones the word `east` moved from the name of a field to its value.*

- **Another kind of content.** When a table becomes a note, all columns went and all words came. What went stands in a strip at the bottom of the same card, with `−` and in red. The same holds for lines of code, for the words of a note and for the file of a picture. An old name stands before the new one, or above the new lines or words. When a note says just the name of the other card, the same words are seen, so they are no difference.
- **Spaces at an end.** The name or value of a column that came or went stands between quotation marks when it begins or ends with white space, or begins with a quotation mark of its own. So does the file of a picture.
- **Pictures.** A new file stands below the name of the picture, with `+` and in green. The old one stands in the strip. The last word of a path is enough, unless both files have the same one in two folders or there is none, as in `garden/`. A box with other cards in it shows no photo, which would lie over them. It says the files that came or went beside its name. When it is too small to be open, it has a round sign instead. Compared is what `icon` says on a card with `shape: image`: a file, also one that the host has not loaded, or a sign such as `star`. On any other card `icon` is not compared. A sign is drawn there and is no difference, and a file is not drawn.
- **What could not be read.** It stands above the board: the number of its line, its words and the reason. The words are only the part of the line that could not be read, such as `width: wide` in `oak { width: wide; left: 5 }`. Two reports name the whole line, and then a new place in that line is a difference too: a `"` that leaves open where the words end, and words between bars that need a line of their own. What both texts have is called "Line 3" as on any board, with the number in the newer text. "New line 3" is only in the newer text. "Old line 3" is only in the older one and stands below the others. The same words in another card or scene are another mistake, so `width: wide` that went from Oak to Elm is an old line and a new one. Each is named as often as it is there. Of the same words twice in one card, nobody can tell which went, so the last one counts as old. When there is no room for all, the last line counts the others and says how many of them are new and how many are old: "and 4 more, 2 new, 2 old". Only the first 48 bytes of the words are shown, so two that differ further on look the same ([#152](https://github.com/hmdfrds/glideboard/issues/152)).
- **Long fields and files.** A long old field or the long name of a file makes the card wide, as a long column does in any table. When the whole board has to fit a narrow window, its letters can become too small to be drawn. The red band stays. Open the board and zoom in to read it.
- **Long notes.** The strip shows at most nine lines of an old note and ends with `…`, as every note does. The rest is in the older text.
- **A note that is only a name.** `plan: Dig the bed { shape: text }` has no lines of its own. Its words count as the name of the card. They stand where an old name stands, and not in the strip.
- **Code has no name.** A name given to a card with code is not seen, so it is not compared, unless there are other cards in it or were before.
- **Not shown yet.** A table, code or note that becomes a box with other cards in it counts as a difference, but the strip is missing there. On the way back, the new columns, lines or words are missing ([#176](https://github.com/hmdfrds/glideboard/issues/176)).

**For a host.** `board.differs`, `board.both`, `State.both` and `marked()` follow these rules. v0.1.2 does not have them yet: it misses, for example, a table that becomes a note with the same name. A host that draws a `board.Node` itself finds the old content of another kind in `before`, a `board.Body`. Old lines of code that became a note are there too, and no longer in `rows`. A card that becomes code has its old name as the first of the `rows`, and no longer in `was`, because code has no place for a name, unless it has or had other cards in it. A picture keeps its `label`. A file that went is in `before` and one that came is in `rows`, each with its whole path. With the same file, both stay empty, also when the name is new. No difference means only that nothing changed that is compared. A place, a colour or a link can be another one. So can the name of a card with code: `State.light` finds the card by it and `Ask` sends it. So do not skip a search index or your own fields when `differs` is false. From `a: Oak { shape: code }` to `a: Elm { shape: code }` it is false. From `a: Oak` to `a: Elm` it is true.

**For a host that reads `board.bad`.** It is a list of `board.Unread` with `line`, `why`, `words`, `mark` and `within`. Up to v0.1.3 it was a list of pairs: `.0` is now `.line`, still counted from 0, and `.1` is `.why`. `words` is the part of the line that could not be read, without the white space around it, or the whole line in the two reports named above. In a comparison `mark` says which text it is from: with `Gone` the number counts in the older text, with `Same` and `New` in the newer one. On any other board it is `Same`. `within` is a number for the scene and the cards around it. It is only there to compare two texts. So leave out `Gone` when you ask whether the newer text has something that could not be read, and before you give a number to `escaped_label`. `differs` and `marked()` are true when something unread came or went. A host that saves a comparison only when `differs` is true now saves these too. `State.line_of` is gone: `words` says what stands there. The helpers `parts` and `behind`, which v0.1.3 leaves visible, are private now.

| Before [#206](https://github.com/hmdfrds/glideboard/issues/206) | Now |
|---|---|
| ![Two unread lines stand above the board. The green card Flower pot looks new.](design/pictures/compare-unread-before.png) | ![Line 5 is named as before. Line 6 is now called New line 6. Below them stands: Old line 4, an arrow to pot, an arrow needs a name on both sides. The green card is the same.](design/pictures/compare-unread.png) |

*A fictional garden plan beside its older text. The older text names the pot too, in an arrow without a beginning.*

**Decision ([#206](https://github.com/hmdfrds/glideboard/issues/206)).** What could not be read has a mark, as cards, arrows and columns have. It is compared by its own words, the reason, and the scene and the cards around it, and not by its line. Otherwise a card that was only pulled would count as a difference when its place stands in the same line, and a line with a thousand such parts would be kept a thousand times. Before, only those of the newer text were named. So a card could look new although the older text names it too, in a line that could not be read. A count alone, "2 lines of the older text could not be read", needs less room, but nobody finds the line by it. A second list for the older text leaves `bad` as it was, but only the words tell that both texts have the same line, and neither list has them. The reason alone does not tell it either: `-> pot` and `-> bud` have the same one. Nor do both together: `width: wide` can stand in two cards, and then the sign could stand on the one that nobody touched. The scene and the cards are kept as one number, made of their names. Their whole path could be long, and each of thousands of reports would keep it again.

**Decision ([#90](https://github.com/hmdfrds/glideboard/issues/90)).** One card keeps one name and one place, so its arrows keep their end. Git treats a file that becomes a link in the same way: one deletion and one creation under one name. Two cards would share a name, and arrows and choices find a card by its name. Drawing the old words in the new shape would lose the two fields of a column.

| Before [#165](https://github.com/hmdfrds/glideboard/issues/165) | Now |
|---|---|
| ![Under two pictures stand file names in place of the names of the cards. Tool shed is a plain card without a sign.](design/pictures/compare-pictures-before.png) | ![Raised bed and Gate keep their names, with the new file in green below. The old file of Raised bed and that of Tool shed stand in a red strip.](design/pictures/compare-pictures.png) |

*A fictional garden plan beside its older text. Raised bed shows another picture, Tool shed lost its picture, Gate got one, and Pond stayed as it was.*

**Decision ([#165](https://github.com/hmdfrds/glideboard/issues/165)).** The file of a picture is content like columns and lines. Before, the two files of a picture stood in the place of its name, so a reader did not see which card it was, and a picture that went had no sign. One more case for that would have needed another one for a new name together with a new file.

**Decision ([#78](https://github.com/hmdfrds/glideboard/issues/78)).** `State.editable` is the one rule for changes. The tools, the drawing of a card on its way and `State.write` ask it. Hiding the tools alone was not enough, because the message handler is public. Returning early for every message would also stop panning and choosing. A check only in `State.write` comes too late, because a dragged card would already move on the screen. A separate type for comparisons would make a wrong call impossible to write, but it changes the calls that hosts use. That would be a question for [#94](https://github.com/hmdfrds/glideboard/issues/94).

## Which scene an edit changes

A scene starts from the values outside of `scenarios` and may say some of them itself. An edit in the view follows who says the value.

| In the scene that is looked at | Result of a change there |
|---|---|
| The card's value comes from outside of the scenes | It changes for all scenes, except where another scene says it itself. |
| The scene says the value itself, also when it is the same one | It changes only here. |
| The scene says `left` or `top` | A drag gives both, only here. |

```text
bed: Seed bed { style.fill: red }
scenarios: {
  late: { bed.style.fill: red }
  next: { pot }
}
```

Paint the bed blue in `late`. The other two scenes stay red.

`board.edited` finds the place in the text by trying. First it replaces the last line that sets this value by the path of the card, such as `bed.style.fill: …`, in any spelling of its name. Only what D2 counts to the words before it, [behind a `\`](#words-between-bars), is replaced last of all, so a new line sets the value there. A name that somebody wrote between quotation marks keeps them in the new line. If there is none, or it does not count, it adds a statement at the end of that scene. A change for all scenes goes before the line of `scenarios`. The last try is a line of its own, right before the bracket of the scene or at the end of the text. After each try it reads the text again and keeps the first one in which only the wanted value is different and every other statement is still there, in its order. The words of a card are tried as they are, in quotation marks and [between bars](#words-between-bars): first in every place the forms that D2 reads as the same words, then the others. A line that [can be read in two ways](#a-line-that-can-be-read-in-two-ways) or has something behind a remark is never one of these places.

A change of a value keeps every remark. Tidy takes a line away when it is nothing but one place of a card, such as `bed.left: 40`. `left` or `top` inside of the card's own brackets, beside another statement, or before a remark stays, so a card can keep one side of its place. When a line goes, an older place in the brackets counts again. A line stays too when its name holds a `#`, `--`, `<`, `*` or `\` that is not between quotation marks (they count only where a name begins), for D2 reads a remark, an arrow, a pattern or an escape there. Everything else is a place when this reader sees one, also where D2 reads the lines around it in another way, as in a remark between `"""` or a variable `vars.pos.left` ([#180](https://github.com/hmdfrds/glideboard/issues/180)). When a card would be lost or the cards would change their order, each line that made a card keeps its name: `bed`. A line that made a card stays whole when its name alone can be read as something else, at the outside or in another card, as for a card `title`. In a card `steps` and `scenarios` are names like any other, so there `steps.left: 5` becomes `steps`. A card whose own name ends like a place, as in `"v1.left": 5`, is no place and stays too. A column of a table and the words of an arrow are no places, whatever they are called. The text is read again as for every edit, and nothing changes when something else would be different ([#88](https://github.com/hmdfrds/glideboard/issues/88)). No edit puts a name that begins with a U+FEFF first in the text, for there it would be the [byte order mark](#a-byte-order-mark-before-the-text) of the file. Another place is taken, or nothing changes. A line with a remark behind its value is not replaced but followed by a new one, for the reader still takes such a remark for a part of the value. What a remark is follows D2: any `#`, except inside of a value that stands in quotation marks as a whole, and except one that begins the value with a letter right behind it, as in `#ff0000`. A new line ends like the first line of the text.

`board.placed` says whether Tidy would change a text. It reads the text several times, so ask once for each new text. `boardview` does that in `State.of`, `State.both` and `State.take`. So a host must not put a text into the fields of `State` itself.

`board.applied` writes every label without a line break exactly, or [refuses it](#which-scene-an-edit-changes): `6" Pot` as it is, and `6"; c` between bars. In v0.1.2 a `"` became `'`, and until [#163](https://github.com/hmdfrds/glideboard/issues/163) the name field turned a typed `"` into `'` too. Now each letter stays as it is typed, on every step to the whole name, and undo brings a deleted `"` back.

**When no try works**, `edited` returns the text as it was and `applied` returns `.None`. This holds for all edits of one call together, so pulling a card never writes only one side of its place. `State.on` gives no `Write` then, and the large view says in a line under its bar "Not changed. Edit the text of the board." It names the card as far as there is room. There is no such line on a comparison. It goes with the next change that can be written, with another scene or text, and when you leave the card with Escape or close the view. While a card is being pulled, Escape only ends the pull, and the line stays. So it does after a click on another card or on the ground. `State.refused` holds it for a host that draws its own. `State.on` gives no `Write` either when the text says so already, and then nothing is said. So after a save that failed, call `s.take` with the text of the file. Check the scene, the card and the line that sets the value before you ask for the edit again. `take` finds the scene by its name. Of two scenes with one name it shows the first, and without such a scene what all scenes start from. The same scene number and card do not show that the same line still sets the value, for the file can have changed. These are refused:

- a card or a scene that is gone, and an edit for a scene whose name is there twice or stands in another scene or card. The view also refuses it for a scene without a name,
- some changes of a card whose name has a quotation mark in it. [Names in quotation marks](#names-in-quotation-marks) says which,
- a key other than `label`, `style.fill`, `left` and `top`, a place that is no number (`nan`, `inf` and a number that is too large are none), and a label with a line break,
- a colour that begins with `"` or has `"` beside a sign that needs quotation marks around the whole value (`{`, `}`, `;`, `#`, `|`, `:`, a space at an end),
- every change of a card with a `"` in its name and a `#` in it that begins a remark for D2, as `6" C#`, and a change that needs a new line in a scene that ends on a [protected line](#a-line-that-can-be-read-in-two-ways),
- a new statement in a scene without its closing bracket, or a line that would fall into a box or a block without its end,
- words that only bars can hold, as `6"; x`, below something that this reader [cannot follow](#words-between-bars), as `a: [@x]`,
- a value in which D2 could begin a list, as `[6"` or `\[ x\`, or a block, as `|x` or the colour `#|`, above a label between bars, when no place takes the value in another form. One such case is a card whose name has a `\` or begins with `@` or `'`. That label would no longer count,
- Tidy when a name that begins with a U+FEFF would become the first one of the text and no other name can stand in front of it. In a call with other edits these are not made either.

**Some boards are read in another way than in v0.1.2**, so an existing board can look different:

| Text | v0.1.2 | Now |
|---|---|---|
| `a: ""` | The card keeps the words it had: its name `a`, or in a scene those from outside | A card without words, as in D2. An arrow with `""` in a scene still keeps its words. |
| `a: "null"`, `a -> b: "null"` | Takes the card or the arrow away | The word null. Without the quotation marks it still takes them away. |
| `a.left: nan`, `inf` or `1e39` | A position | Reported as no number |
| `"v1.2": One` | The card `2` in the card `v1` | One card, with the id `"v1.2"` |
| `"v1.2": One` and below it `v1.2.left: 40`, as an edit in v0.1.2 wrote it | Two cards: `v1`, and in it `2` with the id `v1.2`, the words One and the place 40 | Three cards: `"v1.2"` with the words One and no place, `v1`, and in it `2` with the id `v1.2` and the place 40. Nothing is reported. |
| `"East; West": Stall` | The id `East; West` | The id `"East; West"` |
| `"Seed bed" -> can` beside `Seed bed` | A second card with a quotation mark in its name | An arrow from `Seed bed` |
| `a: { "left": 1 }` | A position | The card `left` in `a` |
| `bed . left: 5` | A card `left` in a second card `bed ` | The position of `bed` |
| `Seeds etc.`, `a..b` | Cards without a name | Reported. `boardsvg` gives no picture of such a board. |
| `a.left: null` beside `a.left -> b` | Takes the card `left` in `a` away | Changes nothing. Write `a."left": null`. The same holds for `top`, `label`, `icon`, `shape` and `link`. |
| `a.style: Blue` | The id `a.style` | The id `a."style"` |
| `a.label: \|glideboard Bud \|`, with one space behind the `:` | A card without words | The words Bud, and a search finds them |
| `b: Oak; a.label: \|glideboard Bud \|` | One card, with the name `b: Oak; a` and no words | The cards `b` and `a`, with the words Oak and Bud |
| `a.label: \|glideboard Bud \|; b: Oak` | The card `a` without words. The lines below belong to the block, up to one that begins with a bar. | The cards `a` and `b`, with the words Bud and Oak |
| `a.label:\|glideboard Bud \|`, and with two spaces or a tab behind the `:` | The words `\|glideboard Bud \|` | The words Bud. Write `a.label: "\|glideboard Bud \|"` for the old ones. |
| `\|; a.label: Pine` or `\|}` as the line that ends a block | What stands behind the bar is left out | It counts, as in D2 ([#92](https://github.com/hmdfrds/glideboard/issues/92)). So it can change a card or close a box. |
| `# note` behind a tab, at the beginning of a line or behind a name | A part of the name, so `# note` alone is a card | A remark, as in D2 |
| `19" rack: Rack { a }`, `a.label: 6" Pot; b: Bud`, `a: "6\" Pot"`, `a: 'Oak; Elm'` | Nothing is reported | The same cards, and the line [is reported](#a-line-that-can-be-read-in-two-ways). `boardsvg` gives no picture of such a board. |
| U+FEFF and `seed: Seed bed`, then `seed -> pot` | Three cards, for the mark is a letter of the first name | Two cards |
| The same with `<U+FEFF>seed.left: 40` below, as an edit in v0.1.2 wrote it | The place of the first card | Another card, and the first one has no place. [Search for it](#a-byte-order-mark-before-the-text) before you take this release. |
| U+FEFF and `# keep`, `title: Shed` or `scenarios: { … }` as the first line | A card | A remark, the title, scenes |
| `"title": Shed`, `"scenarios": { … }` outside of every card | The title, scenes | Cards |
| `Steps: { retry }` outside of every card | The card `Steps`, and `retry` in it | The scene `retry`. Write `"Steps": { retry }` for the card. |
| `steps.left: 5`, `steps.later: { … }`, `a -> steps` outside of every card | Cards | [Left out and reported](#where-scenes-begin). `boardsvg` gives no picture of such a board. |
| `steps: Words`, or `steps` without brackets directly in a scene | Left out | Reported as well, so `boardsvg` gives no picture of such a board. |
| `a: { style: { "fill": red } }`, `a -> b: { "label": x }` | A colour, the words of the arrow | Reported. D2 refuses both. |
| `style.a -> b` | Nothing, and no report | An arrow, and the cards at its ends ([#173](https://github.com/hmdfrds/glideboard/issues/173)). It counts like every other arrow. So `style.a -> b: null` takes away the arrow that `"style".a -> b` made. Without a name at one end, as in `style.a ->`, it is reported, and `boardsvg` gives no picture of such a board. |
| `style."a" -> b` | Nothing, and no report in v0.1.2. v0.1.3 reports it | The same arrow |
| `style . x: int` in a table | A column | A style, and no column. Write `"style . x"`. |

**Look behind the closing bars of blocks**, also when both releases show the same picture. Here both show the word Pine:

```text
a.label: Pine
note: |md
  Seeds
|; a.label: Pine
```

An edit in v0.1.2 changed the first line, for that release did not see the last one. Now the last one counts, and an edit changes it. So when v0.1.2 has written `a.label: Fir` into the first line, the card says Pine now. Decide which of the two is meant, and take the other one out. This search finds such lines, and some others with a bar in them:

```sh
git grep -InE '\|[[:space:]]*[;{}]' -- ':/'
```

A block of one line with something behind it, as `note: |md Oak |; b: Bud`, was no block of one line in v0.1.2. It went on to the next line that begins with a bar, and without a report the lines between were shown as words of the block and set nothing. Without such a line the block was reported as one without an end. Now it ends at its bar, so `b` is a card, and the lines below count.

**Look through a board that v0.1.2 has edited** when a whole name, before a `:` or a `{` or alone, stands between quotation marks and needs them. The lines which that version added for such a card do not have the name as it was written. They mean something else now, mostly without a report. For the row with `v1.2.left: 40`:

- The name is `v1.2`: put it with its marks into the added line, `"v1.2".left: 40`. Then there is one card with its words and the saved numbers. They counted from the card `v1` around it, and now they count from the board, so look where the card stands and move it if need be. This repair fits every such name.
- The card `2` in `v1` is meant, which only a name with a dot allows: take the marks off the first line, `v1.2: One`. Then the board has the two cards of v0.1.2.

The same holds for `top`, `label` and `style.fill`. These are the beginnings of such lines for other names:

| Name | Line that v0.1.2 added |
|---|---|
| `"East; West"` | `East; West.left` |
| `"Old" and "New"` | `Old" and "New.left`, without the first and the last mark |
| `"Bed: north"` | `"Bed.left`, for the name ended at its first `:` |

A path such as `shop."v1.2"` kept its marks, so the lines for this card itself need no repair. But v0.1.2 cut it at each dot and had a card in between, with the id `shop."v1`. There is no such card now. Look for lines that were added for it, such as `shop."v1.left: 5`. Take them out, or give them the whole name if they were meant for the card. A saved `left` or `top` of the card itself counted from this card in between, and now it counts from `shop`. So look where the card stands, and move it if need be.

`Node.words` and `Node.plain` are newer than v0.1.2. A program that keeps ids, for example in links, has to read them again.

**Decision ([#79](https://github.com/hmdfrds/glideboard/issues/79)).** The reader notes which scene says a value (`Node.local`). Comparing the values, as before, cannot tell a red card that says red from one that does not. Looking for the line `bed.style.fill` in the text would miss `bed: { style.fill: red }` and would be a second reader beside the first. Reading the result again costs time with each edit, but no rule has to know every way to write a value.

## Undo in Name

Type `s` after `Oak` on card `a`. Choose card `b`, also called `Oaks`, click Name and press Ctrl+Z. Both cards should still say `Oaks`. The caller receives only the edit to `a`.

[Name](../pkg/boardview/draw.blood) keeps focus, undo and redo when a host changes to a scene that inherits the same label. A scene that declares its own equal label starts a new field. Focus it before typing. Closing the field ends the history. If two scenes have the same name, neither can receive a local write. History for a local label ends even if the ambiguity lasts only one redraw. An inherited label still belongs to the base.

A checked edit, `Set` or `Tidy`, preserves scene order. The view keeps the selected scene by position through that edit so consecutive letters reach the same place. After an external `take` the view still looks up the scene by name.

**For hosts.** Give each open document its own enclosing UI key. Update its text with `State.take`. The field compares what it sees on successive draws. It cannot tell two documents apart when they share a UI scope, card ID, owner and words, or see an intervening change that was never drawn. Deliver `Msg.Name` immediately to the state that drew the field because the message carries only the words. The field’s internal key has changed.

**Decision ([#175](https://github.com/hmdfrds/glideboard/issues/175)).** Use the full card ID and the scene that [receives the edit](../pkg/boardview/boardview.blood). Count the scene name in bytes so a slash in either name cannot move the boundary. A single field key let a matching label keep the previous card's history. Clearing on every scene switch would lose undo on an inherited label. A key based on the text would lose focus after one letter. [Native tests](../pkg/boardview/name_history_tests.blood) check focus and replay the writes.

## Changes since 0.1.1

The v0.1.2 pair keeps the public calls and the [readable table headings](table-headings.md) from [v0.1.1](https://github.com/hmdfrds/glideboard/issues/72). Move the caller's toolchain to 0.0.25, update both pins and run `blood pkg lock`. Check the resulting lock before committing it. Keep the UI and diff grants shown in that tag's [caller manifest](https://github.com/hmdfrds/glideboard/blob/v0.1.2/tools/board_consumer/package.blood.in).

Blood moved its spring tokens into the pure `motion` package. The view now declares that dependency and uses `motion.REFLOW` with the existing spring keys. The column marker is a private function in the view. Extending `board.Node` there passed a local build but failed when a separate project downloaded the package. Moving that helper into the public reader would expose a display detail to every caller.

[Comparison signs](board-signs.md) use centred bars for added and removed cards and for changes hidden inside a closed group.

[Code in linked boards](board-code.md) uses measured text advances across coloured words. When the lettering would be too small, the card omits the code lines.

### Desktop lettering

Blood 0.0.25 [prefers Segoe UI Variable Text](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/ui/win/text_win.c#L932-L940) where available. That can change both glyphs and measured widths. Use the same view style and font environment for measurement and drawing.

The 880 × 472 desktop check at 1× uses the following nursery pictures with the variable font. Seed still points to Nursery tray through **plant**, then Nursery tray points to First leaf through **grow**. The selector shows **Now** in both themes.

| [Light](design/pictures/board-variable-light.png) | [Dark](design/pictures/board-variable-dark.png) |
|---|---|
| ![The three cards in order on a white board.](design/pictures/board-variable-light.png) | ![The same labels and two arrows on dark surfaces.](design/pictures/board-variable-dark.png) |

## What moved

The source is [Workspace at dd6e84b](https://github.com/hmdfrds/workspace/commit/dd6e84bf7733117fc01f2c9ec1a654031a5613b6). The nine reader source and test files are unchanged. The manifest adds a version and updates the description. The view replaces the previous theme service, four view helpers and test harness with local code and Blood's UI. No host pages, projects, data or application services moved.

![Light. Seed, Nursery tray and First leaf joined by arrows labelled plant and grow.](design/pictures/board-light.png)

![The same board on dark surfaces with identical card and arrow positions.](design/pictures/board-dark.png)

These are the transferred view's **Now** scene, 880 × 472 at 1× on Windows. We also rendered the same source in the pinned original with its own theme service. Each pair of PNGs was byte-identical, so the gallery stores one copy per pair. A separate negative control hardwired the dark fills. The assertion expecting two caller-coloured cards failed with `0 != 2`.

| Theme | SHA-256 before and after |
|---|---|
| Light | `20508cc7f05fffef6c22dc2a6b5673374d8f62d5159e45d8b36bc016f308f2b4` |
| Dark | `dd3eb7ac81589197b497ee8d8eeacfa6d60d6ef000b8246c2169ec5db62b68c0` |

## Check a pinned consumer

Use the Blood version of the checkout, 0.0.28 on `main` and 0.0.25 at the tag v0.1.3, a configured Git client with read access, Clang and a native linker. On the shared PC place the following command inside the [one-core queue](../HANDOFF.md#working-on-this-pc). Replace `COMMIT` with the complete 40-character candidate commit already pushed to GitHub. Use only a reviewed commit you trust. The check builds and runs its code.

```sh
python tools/check_consumer.py COMMIT --version 0.1.3 --match-checkout
```

The check starts outside the workspace with an empty package cache. The initial fetch needs network access. Run it in an online shell without `BLOOD_OFFLINE=1`. The last lock check runs offline. [Its manifest](../tools/board_consumer/package.blood.in) pins both packages directly. Importing `board` checks that the host can apply the edits returned by `boardview`. Both must resolve at the same commit, together with Blood's `ui` and `diff` dependencies. The script compares the caller’s `ui` and `diff` dependencies with the repository lock, including their URLs, paths, versions, commits, hashes and callback lists. It also checks the direct `boardview` permission and the empty capability lists of the caller and both board packages. The `board` edge has no such grant. Blood checks the dependency graph and callbacks while building the caller. The exercise runs 92 [external tests](../tools/board_consumer/caller_tests.blood), compares both [desktop nursery PNGs](#desktop-lettering) byte for byte by default and checks the lock again offline. The [market comparison](table-headings.md#repeat-the-comparison) tests table headings separately. Different fonts or rendering backends can affect the byte comparison. Investigate a mismatch before replacing a reference.

Use `--match-checkout` to compare all fetched Blood files in each package with the source under review. This works before publication. For the release check, use the full merge commit and the two `blake3:` hashes in [#174](https://github.com/hmdfrds/glideboard/issues/174). Require a fresh installation by revision first, then by tag.

```sh
python tools/check_consumer.py COMMIT --version 0.1.3 --match-checkout --hashes BOARD_HASH BOARDVIEW_HASH
python tools/check_consumer.py COMMIT --version 0.1.3 --match-checkout --tag --hashes BOARD_HASH BOARDVIEW_HASH
```

`main` has moved on since v0.1.3: `board.bad` has another form ([#206](https://github.com/hmdfrds/glideboard/issues/206)). So run both commands in [the checkout of v0.1.3](https://github.com/hmdfrds/glideboard/tree/ed0f4e55158389d9307b90f6a5f7dd4537c47ca1) with its own caller.

To verify v0.1.2, use Blood 0.0.25 in [that release’s checkout](https://github.com/hmdfrds/glideboard/tree/b041af796a98a65b7d32930514e4fecf07f90c83) with its own caller. Use the old hashes from [#138](https://github.com/hmdfrds/glideboard/issues/138) and substitute them below.

```sh
python tools/check_consumer.py b041af796a98a65b7d32930514e4fecf07f90c83 --version 0.1.2 --match-checkout --tag --hashes BOARD_HASH BOARDVIEW_HASH
```

For v0.1.0 and v0.1.1, use Blood 0.0.21 and [the checker before the upgrade](https://github.com/hmdfrds/glideboard/tree/5dccb1ef597ff7fbd77c68d67b9e8667550d9ffd). Check the hashes against the [original transfer](#original-transfer) or [the heading patch](https://github.com/hmdfrds/glideboard/issues/72).

```sh
python tools/check_consumer.py 271d425da746230e1de567723644f070d595e70a --tag --version 0.1.0
python tools/check_consumer.py 2149dd3da1d58879aa2f4f47858b3ec0e36a4e09 --tag --version 0.1.1
```

Use the same rendering backend and font environment for the byte comparison.

Follow [#4](https://github.com/hmdfrds/glideboard/issues/4) for the release, [#20](https://github.com/hmdfrds/glideboard/issues/20) for cancellation and [#5](https://github.com/hmdfrds/glideboard/issues/5) for the separate application migration.
