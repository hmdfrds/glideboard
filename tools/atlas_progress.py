"""Check the delivered count against the final paint of ten separate squares."""

from math import fsum

from check_svg import NS, ROLES


def _squares(count):
    # Independent of the strip, its ruler and its overlaid dividers.
    boxes = []
    for index in range(10):
        x = 8 + 26 * index
        boxes.append((x, 9, x + 22, 31, True))
        boxes.append((x + 2, 11, x + 20, 29, index < count))
    return boxes


def _ink(boxes, x, y):
    for left, top, right, bottom, ink in reversed(boxes):
        if left <= x < right and top <= y < bottom:
            return ink
    return False


def _cells(boxes):
    # Between consecutive edges the paint is constant. Half-open bounds let
    # the top left coordinate stand for that entire open cell.
    xs, ys = {0, 272}, {0, 40}
    for left, top, right, bottom, _ in boxes:
        xs.update((left, right))
        ys.update((top, bottom))
    xs, ys = sorted(xs), sorted(ys)
    for x, right in zip(xs, xs[1:]):
        for y, bottom in zip(ys, ys[1:]):
            yield x, y, (right - x) * (bottom - y)


def _same_paint(actual, expected):
    for x, y, _ in _cells(actual + expected):
        assert _ink(actual, x, y) == _ink(expected, x, y), f"wrong paint at {x:g},{y:g}"


def _rectangles(svg, width, theme, marks):
    paper, ink = ROLES[theme][:2]
    frame, = svg.findall(NS + "g")
    background, = frame.findall(NS + "rect")
    assert background.get("fill") == paper
    clipped, = frame.findall(NS + "g")
    assert clipped.get("clip-path") == "url(#clip-0)"
    group, = clipped.findall(NS + "g")
    factor = (width - 48) / 272
    scale = group.get("transform")
    assert scale.startswith("scale(") and scale.endswith(")") and float(scale[6:-1]) == factor
    clip = frame.find(f"{NS}defs/{NS}clipPath[@id='clip-0']/{NS}rect")
    assert float(clip.get("width")) == 272 * factor
    assert float(clip.get("height")) == 40 * factor
    assert len(group) == len(marks)
    boxes = []
    for rect, mark in zip(group, marks):
        assert rect.tag == NS + "rect" and mark["kind"] == "rect"
        assert set(rect.attrib) == {"id", "x", "y", "width", "height", "fill"}
        assert rect.get("id") == "mark-0-" + mark["name"]
        assert rect.get("fill") == {"paper": paper, "ink": ink}[mark["fill"]]
        x, y, w, h = (float(rect.get(k)) for k in ("x", "y", "width", "height"))
        a, b = mark["a"], mark["b"]
        assert (x, y) == (min(a["x"], b["x"]), min(a["y"], b["y"]))
        assert (w, h) == (abs(a["x"] - b["x"]), abs(a["y"] - b["y"]))
        assert 0 <= x <= x + w <= 272 and 0 <= y <= y + h <= 40
        boxes.append((x, y, x + w, y + h, rect.get("fill") == ink))
    return boxes


def _token(data, item):
    span = item["span"]
    start, end = span["start"], span["end"]
    assert span["line"] == data.count(b"\n", 0, start) + 1
    assert span["column"] == start - data.rfind(b"\n", 0, start)
    return data[start:end].decode()


def _read(run, data, count, *flags):
    report = run.inspect(data, *flags)
    assert report["scene"] == "base" and report["scenes"] == ["base"]
    fact, = report["bindings"]
    assert (fact["name"], fact["owner"], fact["unit"]) == ("delivered", "base", "")
    assert fact["previewable"] and not fact["inherited"] and fact["temporary"] is bool(flags)
    assert fact["grid"] == {"low": "0", "high": "10", "step": "1"}
    assert fact["value"] == str(count)
    assert fact["original"] == fact["spelling"] == _token(data, fact) == ("7" if flags else str(count))
    frame, caption = report["panels"]
    assert (frame["kind"], frame["width"], frame["height"]) == ("drawing", 272, 40)
    assert caption["kind"] == "caption" and caption["uses"] == ["delivered"]
    assert caption["text"] == f"{count} of 10 delivered. Count filled squares from the left."
    assert "{delivered}" in _token(data, caption)
    marks = frame["elements"]
    assert [m["name"] for m in marks if m["uses"]] == ["remaining"]
    for mark in marks:
        assert _token(data, mark) == mark["name"]
        assert mark["uses"] == (["delivered"] if mark["name"] == "remaining" else [])
    pictures = {}
    for width, theme, svg in run.pages(data, report, *flags):
        label = ("Trial · " if flags else "") + f"base.delivered = {count}"
        words = "".join(t.text or "" for t in svg.iter(NS + "text"))
        assert words.endswith(caption["text"] + label)
        assert "remaining delivered." in svg.findtext(NS + "desc")
        pictures[width, theme] = _rectangles(svg, width, theme, marks)
    assert set(pictures) == {(w, t) for w in (320, 960) for t in ("light", "dark")}
    return report, pictures


def _wrong_drawings(run, docs):
    # All three are legal drawings whose caption and declared count still agree.
    hole = b"  hole = rect (192,11) (210,29) fill paper\n  extra = rect (218,11) (236,29) fill ink\n"
    bridge = b"  bridge = rect (212,14) (216,15) fill ink\n"
    for count, data, origin in (
        (8, docs[8].replace(b"\n}", b"\n" + hole + b"}"), "192,11"),
        (8, docs[8].replace(b"\n}", b"\n" + bridge + b"}"), "212,14"),
        (10, docs[10].replace(b"10..262", b"10..270"), "262,11"),
    ):
        _, pictures = _read(run, data, count)
        for boxes in pictures.values():
            if origin == "192,11":
                area = fsum(size for x, y, size in _cells(boxes) if _ink(boxes, x, y))
                assert area == 4192
            if origin == "212,14":
                assert all(_ink(boxes, 19 + 26 * i, 20) == (i < 8) for i in range(10))
            run.broken(_same_paint, "wrong paint at " + origin, boxes, _squares(count))


def check_progress(run):
    docs = {n: run.document("progress", "--delivered", str(n)) for n in range(11)}
    reports, pages = {}, {}
    for n, data in docs.items():
        reports[n], pages[n] = _read(run, data, n)
        marks = reports[n]["panels"][0]["elements"]
        mask, = (m for m in marks if m["name"] == "remaining")
        assert mask["a"] == dict(x=(100 + 252 * n) / 10, y=11)
        assert mask["b"] == dict(x=262, y=29) and mask["fill"] == "paper"
        for boxes in pages[n].values():
            _same_paint(boxes, _squares(n))

    trial, preview = _read(run, docs[7], 8, "--preview", "delivered", "8")
    assert trial["panels"] == reports[8]["panels"] and preview == pages[8]
    for key, before in pages[7].items():
        _same_paint(pages[8][key], before + [(192, 11, 210, 29, True)])

    request = ("set", "delivered", "8", "--expect", "7")
    proposal = run.json(docs[7], *request)
    assert proposal["changed"] is True and proposal["read_by"] == ["base"]
    assert (proposal["name"], proposal["owner"]) == ("delivered", "base")
    assert proposal["before"] == proposal["expected"] == _token(docs[7], proposal) == "7"
    assert proposal["after"] == proposal["value"] == "8"
    span = proposal["span"]
    assert span == reports[7]["bindings"][0]["span"] == trial["bindings"][0]["span"]
    assert docs[7][:span["start"]] + proposal["after"].encode() + docs[7][span["end"]:] == docs[8]
    run.failure(docs[8], "edit_conflict", *request)
    for value in ("7.5", "11"):
        run.bad("progress", "range", "--delivered", value)
        run.failure(docs[7], "edit_invalid", "set", "delivered", value, "--expect", "7")
        run.failure(docs[7], "off_grid", "inspect", "--preview", "delivered", value)
    _wrong_drawings(run, docs)
