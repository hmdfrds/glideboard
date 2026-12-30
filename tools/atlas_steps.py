"""Separate a return to a graph node from another occurrence of the same title."""

from copy import deepcopy
import csv
from io import StringIO

from check_art_svg import NS, coords


ORIGINAL = [(1, "Draft"), (2, "Review"), (3, "Pack"), (4, "Review")]


def numbered(steps):
    # Encode one field at a time. A comma inside a title stays in that title.
    names = StringIO()
    csv.writer(names).writerows([title] for _, title in steps)
    labels = (f"{i}. {field}" for i, field in enumerate(names.getvalue().splitlines(), 1))
    count = "1 step" if len(steps) == 1 else f"{len(steps)} steps"
    return count + ". " + ", ".join(labels) + "."


def sequence(report, steps):
    frame, = report["frames"]
    assert (frame["width"], frame["height"]) == (272, 40 * len(steps))
    assert frame["ground"]["name"] == "paper"
    assert report["caption"] == numbered(steps)
    assert [obj["path"] for obj in frame["instances"]] == [f"step{k}" for k, _ in steps]
    marks = {m["path"]: m for m in frame["marks"]}
    assert len(marks) == len(frame["marks"]) == 6 * len(steps) - 3
    for i, (key, title) in enumerate(steps):
        y = 20 + 40 * i
        name = f"step{key}"
        dot = marks[name + ".dot"]
        assert dot["ink"]["name"] == "teal"
        assert (dot["kind"], dot["radius"], dot["centre"]) == ("circle", 6, dict(x=48, y=y))
        for prefix, text, dx in (("number", str(i + 1), -28), ("title", title, 110)):
            label = marks[f"{prefix}{key}"]
            assert label["ink"]["name"] == "ink"
            assert label["kind"] == "text" and label["text"] == text, prefix + " reading"
            assert [s["path"] for s in label["links"]] == [name + ".centre"]
            assert label["at"] == dot["centre"] and label["offset"] == dict(x=dx, y=6)
        if i == len(steps) - 1:
            break
        target = f"step{steps[i+1][0]}"
        for prefix, anchor, start in (("from", name + ".exit", (48, y + 9)),
                                      ("left", target + ".left", (43, y + 24)),
                                      ("right", target + ".right", (53, y + 24))):
            line = marks[f"{prefix}{key}"]
            assert line["ink"]["name"] == "ink", "arrow ink"
            assert line["kind"] == "line" and line["width"] == 2
            assert [s["path"] for s in line["links"]] == [anchor, target + ".tip"], "step endpoints"
            assert (line["a"]["x"], line["a"]["y"]) == start and line["b"] == dict(x=48, y=y + 30)
    return marks


def graph(chain, names, edges):
    assert chain["kind"] == "chain"
    assert [(e["from"], e["to"]) for e in chain["edges"]] == [([a], [b]) for a, b in edges], "graph links"
    assert [node["path"] for node in chain["nodes"]] == [[name] for name in names], "graph nodes"


def check_steps(run):
    for start, finish in (("Review", "Review"), ("Review1", "Review2")):
        data = f"glide 1\nDraft -> {start} -> Pack -> {finish}\n".encode()
        chain, = run.inspect(data)["panels"]
        edges = [("Draft", start), (start, "Pack"), ("Pack", finish)]
        nodes = ["Draft", start, "Pack"] if start == finish else ["Draft", start, "Pack", finish]
        graph(chain, nodes, edges)
        if start == finish:
            chain["nodes"].append(dict(chain["nodes"][1]))
            run.broken(graph, "graph nodes", chain, nodes, edges)
            chain["nodes"].pop()
            # The same two words, but both at one end.
            chain["edges"][0].update({"from": [], "to": ["Draft", start]})
            run.broken(graph, "graph links", chain, nodes, edges)

    def draw(steps, *actions, guide=False):
        data = run.document("steps", *actions)
        report = run.inspect(data)
        marks = sequence(report, steps)
        if guide:
            n, = (i for i, line in enumerate(data.splitlines(), 1) if line.startswith(b"  title4 = "))
            assert marks["title4"]["span"]["line"] == n
            text = run.call(run.glide, ("inspect", "-", "--at", "1", "title4", "--text"), data).decode()
            assert report["caption"] in text and "title2" not in text
            assert f"  title4  ink  •  line {n}" in text.splitlines()
        for width, theme, root in run.pages(data, report):
            frame, = root.findall(NS + "g")
            scale = float(frame[1].get("width")) / 272
            clip = frame[2]
            for panel, label in zip(clip[1::2], clip[2::2]):
                x, w = coords(panel, "x", "width")
                if label.get("data-path").startswith("title"):
                    assert x >= scale * 60, (width, theme)
                else:
                    assert x + w <= scale * 36, (width, theme)
        return report

    draw(ORIGINAL, guide=True)
    pick = ("--select", "4")
    draw(ORIGINAL[:3] + [(5, "Seal"), (4, "Approve")], *pick, "--before", "Seal", "--rename", "Approve", guide=True)
    inserted = ORIGINAL[:3] + [(5, "Review"), (4, "Approve"), (6, "Review")]
    result = draw(inserted, *pick, "--before", "Review", "--append", "Review", "--rename", "Approve")
    hidden = deepcopy(result)
    sequence(hidden, inserted)["from3"]["ink"] = hidden["frames"][0]["ground"]
    run.broken(sequence, "arrow ink", hidden, inserted)
    stale = deepcopy(result)
    marks = sequence(stale, inserted)
    marks["number4"]["text"] = "4"
    run.broken(sequence, "number reading", stale, inserted)
    marks["number4"]["text"] = "5"
    marks["from3"]["links"][1]["path"] = "step4.tip"
    run.broken(sequence, "step endpoints", stale, inserted)

    four = draw(ORIGINAL[:3] + [(4, "A, 5. B")], *pick, "--rename", "A, 5. B")
    five = draw(ORIGINAL[:3] + [(4, "A"), (5, "B")], *pick, "--rename", "A", "--append", "B")
    assert four["caption"].endswith('4. "A, 5. B".') and five["caption"].endswith("4. A, 5. B.")
    draw(ORIGINAL[3:], *(("--select", "1", "--delete") * 3))

    replace = (*pick, "--delete", "--append", "Review")
    run.bad("steps", "selection", *replace, "--rename", "Approve")
    draw(ORIGINAL[:3] + [(5, "Approve")], *replace, *pick, "--rename", "Approve")
    for title in ('"<{n}>\\', "--delete", "Café", "W" * 10):
        draw(ORIGINAL[:3] + [(4, title)], *pick, "--rename", title)
    run.bad("steps", "layout", *pick, "--rename", "W" * 11)
    run.bad("steps", "layout", *pick, "--rename", "\u3000")
    run.bad("steps", "title", *pick, "--rename", "a\n}")
    run.bad("steps", "title", *pick, "--rename", "é" * 17)
    run.bad("steps", "selection", "--before", "Pack")
    run.bad("steps", "usage", *pick, "--rename")
    for bad in ("0", "5", "01", "+3"):
        run.bad("steps", "range", "--select", bad)
