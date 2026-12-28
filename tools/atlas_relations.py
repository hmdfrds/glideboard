"""Check who owns each count and who receives each message after a layout edit."""

from copy import deepcopy
from itertools import permutations

from check_art_svg import NS, coords


MESSAGES = {
    "call": ("desk", "store", "call Hold", "Desk calls Hold on Store."),
    "reply": ("store", "desk", "reply Held", "Store replies Held to Desk."),
    "signal": ("store", "bay", "signal Held", "Store signals Held to Bay."),
}


def point(x, y):
    return {"x": x, "y": y}


def drawing(report, height, anchor_count, mark_count):
    frame, = report["frames"]
    assert (frame["width"], frame["height"], frame["ground"]["name"]) == (272, height, "paper")
    anchors = {a["path"]: a["position"] for a in frame["anchors"]}
    marks = {m["path"]: m for m in frame["marks"]}
    assert len(anchors) == len(frame["anchors"]) == anchor_count
    assert len(marks) == len(frame["marks"]) == mark_count
    for m in marks.values():
        assert m["ink"]["name"] == "ink"
        if m["links"]:
            points = [m["at"]] if m["kind"] == "text" else [m["a"], m["b"]]
            assert [anchors[link["path"]] for link in m["links"]] == points, m["path"]
    return marks


def line(marks, path, a, b, *links):
    m = marks[path]
    assert (m["kind"], m["width"]) == ("line", 2)
    assert (m["a"], m["b"]) == (a, b), path + " endpoints"
    assert tuple(link["path"] for link in m["links"]) == links, path


def label(marks, path, text, size, anchor, at, dx=0, dy=0):
    m = marks[path]
    assert (m["kind"], m["size"]) == ("text", size)
    assert m["text"] == text, path + " text"
    assert [link["path"] for link in m["links"]] == [anchor] and m["at"] == at, path
    assert m["offset"] == point(dx, dy), path + " offset"


def classes(report, count, swap):
    words = "exactly one" if count == "1" else "zero or one"
    assert report["caption"] == f"Each task belongs to {words} list. A list can have zero or more tasks."
    marks = drawing(report, 104, 6, 13)
    left, right = ("list", "task") if swap else ("task", "list")
    for name, x in ((left, 43), (right, 229)):
        corners = [point(x + dx, y) for dx, y in ((-34, 24), (34, 24), (34, 80), (-34, 80))]
        for side, a, b in zip(("north", "east", "south", "west"), corners, corners[1:] + corners[:1]):
            line(marks, name + "." + side, a, b)
        label(marks, name + "Name", name.title(), 16, name + ".name", point(x, 58))
    ends = {left: (left + ".right", point(77, 52), 29), right: (right + ".left", point(195, 52), -29)}
    line(marks, "membership", ends["task"][1], ends["list"][1], ends["task"][0], ends["list"][0])
    for name, text in (("task", "0..*"), ("list", count)):
        anchor, at, dx = ends[name]
        label(marks, name + "Count", text, 14, anchor, at, dx, -12)
    return marks


def messages(report, lanes, order):
    assert report["caption"] == " ".join(MESSAGES[key][3] for key in order)
    marks = drawing(report, 224, 15, 18)
    x = dict(zip((name.lower() for name in lanes), (40, 136, 232)))
    for name, pos in x.items():
        line(marks, name + ".life", point(pos, 40), point(pos, 216))
        label(marks, name + "Name", name.title(), 16, name + ".name", point(pos, 25))
    gaps = {}
    for key, y in zip(order, (80, 140, 200)):
        sender, receiver, text, _ = MESSAGES[key]
        start, end = x[sender], x[receiver]
        direction = 1 if start < end else -1
        origin, tip = sender + "." + key, receiver + "." + key
        line(marks, key, point(start, y), point(end, y), origin, tip)
        for wing, dy in (("Upper", -5), ("Lower", 5)):
            line(marks, key + wing, point(end - 10 * direction, y + dy), point(end, y), tip + wing, tip)
        label(marks, key + "Label", text, 12, origin, point(start, y), 48 * direction, -14)
        gaps[key + "Label"] = (*sorted((start, start + 96 * direction)), y)
    return marks, gaps


def clear_lanes(root, width, gaps):
    # Backings use display coordinates. Even a two-lane arrow gets just the first gap.
    scale = min((width - 48) / 272, 540 / 224)
    group, = root.findall(NS + "g")
    clip = group[2]
    panels = {text.get("data-path"): rect for rect, text in zip(clip[1::2], clip[2::2])}
    for path, (left, right, row) in gaps.items():
        x, y, w, h = coords(panels[path], "x", "y", "width", "height")
        assert (left + 1) * scale < x < x + w < (right - 1) * scale, path + " covers lane"
        assert (row - 54) * scale < y < y + h < (row - 6) * scale, path
    return panels


def check_relations(run):
    for count in ("1", "0..1"):
        for flags in ((), ("--swap",)):
            data = run.document("classes", "--lists-per-task", count, *flags)
            report = run.inspect(data)
            classes(report, count, bool(flags))
            run.pages(data, report)
            if flags and count == "0..1":
                altered = deepcopy(report)
                marks = classes(altered, count, True)
                marks["listCount"]["text"] = "1"
                run.broken(classes, "listCount text", altered, count, True)
                marks["listCount"]["text"] = count
                # Swap the visible positions but keep both links to the correct owners.
                marks["taskCount"]["offset"]["x"] -= 60
                marks["listCount"]["offset"]["x"] += 60
                run.broken(classes, "taskCount offset", altered, count, True)

    for lanes in permutations(("Desk", "Store", "Bay")):
        for order in (("call", "reply", "signal"), ("call", "signal", "reply")):
            data = run.document("messages", "--lanes", *lanes, "--order", *order)
            report = run.inspect(data)
            _, gaps = messages(report, lanes, order)
            crossing = lanes == ("Desk", "Bay", "Store") and order[1] == "reply"
            for width, theme, root in run.pages(data, report):
                clear_lanes(root, width, gaps)
                if crossing and (width, theme) == (320, "light"):
                    covered = deepcopy(root)
                    clear_lanes(covered, width, gaps)["callLabel"].set("width", "100")
                    run.broken(clear_lanes, "callLabel covers lane", covered, width, gaps)
            if crossing:
                altered = deepcopy(report)
                marks, _ = messages(altered, lanes, order)
                call = marks["call"]
                call["a"], call["b"] = call["b"], call["a"]
                call["links"].reverse()
                run.broken(messages, "call endpoints", altered, lanes, order)
                altered = deepcopy(report)
                marks, _ = messages(altered, lanes, order)
                reply, signal = marks["replyLabel"], marks["signalLabel"]
                reply["text"], signal["text"] = signal["text"], reply["text"]
                run.broken(messages, "replyLabel text", altered, lanes, order)

    run.bad("classes", "range", "--lists-per-task", "2")
    run.bad("classes", "usage", "--lists-per-task")
    run.bad("classes", "usage", "--swap", "--swap")
    run.bad("messages", "range", "--lanes", "Desk", "Store", "Store")
    run.bad("messages", "range", "--order", "reply", "call", "signal")
    run.bad("messages", "usage", "--order", "call", "reply")
