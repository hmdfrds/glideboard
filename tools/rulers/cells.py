"""Keep equal readings bound to their original rows and columns."""

from copy import deepcopy

from check_rows import LOCK, spelling, trace
from check_rows_svg import check_readings, check_selection
from check_svg import NS, page


def cell(report, key, column):
    row, = [r for r in report["table"]["rows"] if r["key"] == key]
    value, = [c for c in row["cells"] if c["column"] == column]
    return value


def reference(report, key, column):
    return dict(column=column, key=key, span=cell(report, key, column)["span"])


def redirect(run, data, report, key, column, target, reason):
    """Move a cell and every reference together so all spellings still agree."""
    changed = deepcopy(report)
    value = cell(changed, key, column)
    original = value["span"]
    new_token = spelling(data, target)
    assert target != original and new_token.strip(" \t") == value["spelling"]
    value["spelling"] = new_token
    words = [w["cell"] for w in changed["words"] if "cell" in w]
    marks = [m for frame in changed["frames"] for m in frame["marks"]]
    refs = words + [r for item in marks + changed["notices"] for r in item["uses"]]
    uses = [r for r in refs if r["key"] == key and r["column"] == column]
    assert uses and (any(r in words for r in uses) == (key == report["pick"]["key"]))
    for item in [value, *uses]:
        assert item["span"] == original
        item["span"] = target.copy()
    run.broken(trace, reason, changed, data)


def reading(run, data, name, key, caption):
    flags = "--pick", name, key
    report = run.inspect(data, *flags)
    trace(report, data)
    assert report["pick"]["name"] == name and report["pick"]["key"] == key
    assert report["caption"] == caption
    title = f"{report['table']['name']} · {name} = {key}"
    for theme in ("light", "dark"):
        root = page(run.render(data, 960, theme, *flags), 960, theme)
        text = root.findall(NS + "text")
        assert [t.text for t in text[:3]] == [f"Observations · {theme.title()}", title, caption]
        table = check_readings(text, report["table"]["rows"], key, 960)
        assert root.findtext(NS + "desc").endswith(table)
        items = {e.get("id"): e for e in root.iter() if e.get("id")}
        _, plot = [g for g in root.findall(NS + "g") if g.find(NS + "defs") is not None]
        check_selection(plot, report["frames"][1], 1, key, items, theme)
    return report


def check(run, journey):
    source = LOCK.read_bytes()
    lock = reading(run, source, "now", "wait", "At 4 min the chamber reads 4 m. Gates — Both shut.")
    time = cell(lock, "wait", "time")["span"]
    for key, reason in (("go", "cell row"), ("wait", "cell column")):
        redirect(run, source, lock, key, "level", time, reason)
        redirect(run, source, lock, "wait", "time", cell(lock, key, "level")["span"], reason)

    # Decimal accepts surrounding whitespace. A span for a proposed edit
    # must still identify the token alone, even when one separator is left.
    level = cell(lock, "shut", "level")["span"]
    assert source[level["end"]:level["end"] + 2] == b"  "
    redirect(run, source, lock, "shut", "level", dict(level, end=level["end"] + 1), "token boundary")

    # The first # belongs to the value. The next starts a comment with a duplicate.
    lines = source.splitlines()
    line = time["line"] - 1
    lines[line] = b'\twait\t4  \t4\t"Both # shut"# "Both # shut"'
    extra = b"\r\n".join(lines)
    quoted = run.inspect(extra, "--pick", "now", "wait")
    trace(quoted, extra)
    gates = cell(quoted, "wait", "gates")
    assert gates["value"] == "Both # shut"
    span = gates["span"]
    start = extra.rindex(gates["spelling"].encode())
    shift = start - span["start"]
    duplicate = dict(span, start=start, end=span["end"] + shift, column=span["column"] + shift)
    redirect(run, extra, quoted, "wait", "gates", duplicate, "cell column")

    caption = "Market. River 17 min. Park 12 min."
    before = reading(run, journey, "pair", "noon", caption)
    rows = before["table"]["rows"]
    assert [r["key"] for r in rows] == ["dusk", "noon", "dawn", "close"]
    lines = journey.splitlines(keepends=True)
    i, j = [r["span"]["line"] - 1 for r in rows[:2]]
    lines[i], lines[j] = lines[j], lines[i]
    moved = b"".join(lines)
    after = reading(run, moved, "pair", "noon", caption)
    assert [r["key"] for r in after["table"]["rows"]] == ["noon", "dusk", "dawn", "close"]
    for column, expected in (("park", "12"), ("note", "Market")):
        assert cell(before, "noon", column)["span"] != cell(after, "noon", column)["span"]
        for data, report in ((journey, before), (moved, after)):
            assert cell(report, "dusk", column)["value"] == cell(report, "noon", column)["value"] == expected
            other = cell(report, "dusk", column)["span"]
            redirect(run, data, report, "noon", column, other, "cell row")
    assert LOCK.read_bytes() == source
