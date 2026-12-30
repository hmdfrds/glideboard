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

**`glide check` and `glide inspect` read these forms. `glide render` and the viewer refuse them with `graph_not_drawn` and the first place that they cannot draw.** Links without names, words and groups are still drawn. `render --frame` draws one frame by its number and skips captions and graphs, so it works beside them. `glide set` refuses a file where words in the graph read a value, because it cannot check their length in every scene yet.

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
| `a -> b`, a blank line and `b -> a` | Two pictures of boxes and arrows | One graph with a circle, drawn as a list |
| Several hundred links, a few in each graph | Many small pictures | One long list. `glide render` refuses it when it passes the size of a page. The viewer shows at most 32 links in all, as before |
| Links below a frame or a caption, when links stand above it too | Another graph | Refused (`graph_order`) |
| `from`, `to` and the names of the nodes in the JSON of `glide inspect` | A name | A list of names in `from`, `to` and `path`. `made_by` and `group` are new |
| A graph in `glide inspect --text` | One line for each link | One more line for each thing |
| A link to the name of a value or a scene | Refused (`node_collision`) | Refused (`expected_thing`) |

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
