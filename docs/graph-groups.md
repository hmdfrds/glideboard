# Name the things in a graph

Two docks can both have a boat called `a`. Which one does an arrow reach?

```text
glide 1
rate = 2
dock = "Dock" {
  a = "Red boat"
  one = a -> park.a "{rate} an hour"
}
park = "Park" {
  a = "Blue boat"
}
```

```mermaid
flowchart LR
  subgraph dock[Dock]
    A[Red boat]
  end
  subgraph park[Park]
    B[Blue boat]
  end
  A -->|one · 2 an hour| B
```

Inside `dock`, `a` is the red boat. From there `park.a` is the blue one. The words of the arrow read `rate`. The arrow is `dock.one`, because it was written in `dock`. `park` can have an arrow `one` as well, even between the same two boats.

`glide check`, `inspect`, `set`, `render` and the [viewer](viewer.md) work with these forms. `render --frame` draws one frame by its number and skips captions and graphs.

## The picture

`glide render` draws such a graph as two lists: every thing within its groups, then one row for each link. A plain chain keeps its picture.

![Two groups with one boat in each, and below them the row of the link from the red to the blue boat.](design/pictures/graph-lists.svg)

*The example above, from `glide render` with `--width 720 --theme light`.*

- Each box has the words and, below them in small letters, the path. So two boats called `a` stay apart, and words such as `dock.a` cannot pass for a path.
- From a page width of 720 the ends of a link stand beside each other, with the words above the arrow and its name below. On a narrower page they stand one above the other.
- A link without a name that was written in a group says so, as in `in dock`. A group with nothing in it says `empty group`.
- A page is at most 16,384 units tall. That holds about 250 things and links together when their words are short. On a page narrower than 720 a link takes more room, so about 100 links fit. A longer graph gives `render_limit`. Read it with `glide inspect`.

Opened by itself, the page is a document with two lists for a screen reader. Each item has its parts as images with a name: a thing, or the start, the label and the end of a link, such as “from Red boat, dock.a”, “named dock.one, words 2 an hour” and “to Blue boat, park.a”. The structure follows the [W3C guidance on names](https://www.w3.org/WAI/ARIA/apg/practices/names-and-descriptions/) and was not tried with a screen reader yet. Shown through an `<img>`, the page needs a text of its own there, as every picture does.

**Decision ([#182](https://github.com/hmdfrds/glideboard/issues/182)).** A list leaves nothing out, whatever the graph looks like. Placing the boxes in two dimensions comes as a step of its own, with a new layout. A copy of the placement that the old boards use drew 16 of 100 random graphs with 24 boxes without a fault to the right, and none downwards ([measurement and its limits](https://github.com/hmdfrds/glideboard/issues/182#issuecomment-8231632328)). The list stays for graphs that a placement cannot show.

## In the viewer

The [viewer](viewer.md) shows the same two lists, with the same names for a screen reader. While a ring is dragged, the words of the graph stay as they were at the press. On release they show the new value. With Compare, the graph of the source says that it is the pinned one.

![The viewer with the graph of the two boats. The dock and the park stand one above the other, each with its boat. Below them an arrow with the words 2 an hour leads from the red boat to the blue one. The value rate stands beside the graph.](design/pictures/graph-lists-native.png)

*The first example of this page in the viewer, 1,120 units wide.* [In Dark](design/pictures/graph-lists-dark-native.png) · [At 320 units the ends of the link stand one above the other](design/pictures/graph-lists-narrow-native.png)

A window takes 64 things, 32 links and 4,096 bytes of words, captions included. Each link shows the words and paths of both its ends again. All that the lists draw may take 8,192 bytes. The viewer names the limit that a document, a scene or a step passes. `glide render` is limited by [the height of its page](#the-picture) instead. `glide inspect` still gives the text of a graph that only the window refuses.

The ends of a link stand beside each other when the panel has 672 units of room. The rows break where the real font needs it, so they can differ from those of `glide render`. Beside a long caption a path can still break too early, or move after the first frame ([#231](https://github.com/hmdfrds/glideboard/issues/231)). A word wider than its row breaks between two letters.

## The rules

| Write | Meaning |
| --- | --- |
| `a = "Words"` | A thing with a name and words. |
| `a = "Words" {` … `}` | A thing that holds other things and links. The brace closes on a line of its own. |
| `a -> b -> c` | Links without a name. |
| `one = a -> b "Words"` | One link with a name, words or both. |
| `dock.a` | The thing `a` in the group `dock`. |

- **One table of names.** Values, scenes, things and links at the top of a file share it. A second use of a name is refused with both places. Each group has a table of its own. A frame keeps its own names, as before.
- **A path is looked up here and in every group around.** If two of them have an answer, the path is refused (`two_meanings`). The nearest never wins silently.
- **The first thing with words closes the graph**, wherever it stands. From then on a link to an unknown name is refused (`unknown_thing`). Without such a thing, `seed -> tree` still makes both.
- **One graph for each file.** Blank lines, comments, values and scenes do not divide it. A frame or a caption ends it (`graph_order`).

## What changes for a file from v0.1.3

| In the file | v0.1.3 | Now |
| --- | --- | --- |
| Links on both sides of a blank line, a value or a scene | Two graphs. `b` in both was two things | **One graph, without a message.** `b` is one thing |
| `a -> b`, a blank line and `b -> a`, or `a -> b` once more | Two pictures of boxes and arrows | One graph, drawn as a list |
| Several hundred links, a few in each graph | Many small pictures | One long list. `glide render` refuses it when it passes the size of a page. The viewer shows at most 32 links in all, as before |
| Links below a frame or a caption, when links stand above it too | Another graph | Refused (`graph_order`) |
| `from`, `to` and the names of the nodes in the JSON of `glide inspect` | A name | A list of names in `from`, `to` and `path`. `made_by` and `group` are new |
| A graph in `glide inspect --text` | One line for each link | One more line for each thing |
| A link to the name of a value or a scene | Refused (`node_collision`) | Refused (`expected_thing`) |
| A dot where none belongs, as in `x = .5` | Refused (`character`) | Refused with the code of that place, here `syntax_number` |
| An error in the JSON of any command | `code`, `message` and `span` | Also `related`, when the message speaks of other places |

The first row needs a look by a person. `a -> b`, a blank line and `b -> c` drew two pictures with two arrows. Now it is the chain from `a` to `c`. Give the second `b` another name if it is another thing. A second picture needs a file of its own for now. The program cannot tell which of the two was meant, so it changes no file.

## Why a path never picks the nearest

Take a link to `cache`, and later somebody adds a group with its own `cache` around that link. If the nearest name won, the old arrow would move without a changed line.

| Way to look up | Used by | Moved after adding or deleting a thing | Moved after renaming a thing |
| --- | --- | ---: | ---: |
| The nearest group wins | block scope in most languages | 5,073 | 4,956 |
| Look everywhere, refuse two answers | chosen here | 0 | 600 |

The counts are mentions that then reach another thing without a message. They come from a model of the rule in Python over all 343 trees of up to four things with three names, with paths of up to three names. A second, separately written model gives the same four numbers. They show what the rule does. The [group tests](../pkg/glide/graph_groups_tests.blood) check the reader.

A rename can still give a path another target. In a group `yard`, the link `p -> yard.shed` reaches the group `shed`, which holds a smaller `shed`. Rename that group to `yard` as well, and the same path reaches the smaller `shed`. The reader sees one file and no rename, so look at the arrows after renaming a group.

A full path from the top everywhere would be safe as well. It costs the most typing inside a group, and moving a group would change every line in it.

## Why a declared thing closes the graph

One wrong letter in `sead -> tray` used to add a box. After the first declared thing it is an error. The rule has a limit: a file that declares `sead` as well is accepted, because the declaration says that the name is meant. Compare the list of things that `glide inspect --text` prints at the end of a graph.

## Room for more

[LikeC4](https://likec4.dev/dsl/views/) and [Structurizr](https://docs.structurizr.com/dsl/language) keep one model and show it in many views. [D2](https://d2lang.com/tour/composition/) gives each layer a named block. These choices keep a named block possible here without changing the meaning of a file from today:

- The first word before `=`, `->` or `.` is always a name. Every other new form is refused today.
- Whether links may make things is a property of the graph, not of the file.
- Paths in the output are lists of names. The name of a graph could stand in front.

## Cost

A thing or a link costs one of the 1,024 items, as before. Words cost one item for each piece, and their first piece pays for the thing or link itself. Groups can lie in each other twelve deep. `glide inspect` writes every path in full, so its answer can be much longer than the file: a file of 0.26 MB gives 3.8 MB. That is the longest answer known and no limit. The [limit tests](../pkg/glide/graph_limits_tests.blood) check both sides of the item and token counts, the [group tests](../pkg/glide/graph_groups_tests.blood) the depth.
