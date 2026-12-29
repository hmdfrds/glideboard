"""Follow paint sites from the catalog. All edits are in-memory copies on stdin."""

from copy import deepcopy
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_composition import EXAMPLES, SCHEMA, paint_fields, spelling
from check_conditions import span
from check_discovery import Client, available, ordered, read, select
from check_questions import reject
from paint_garden import paints, prints


def sites_from(spec, mark, focused):
    """Use the advertised locations even if the old fields still exist."""
    try:
        scope = read(focused, spec["from"])
        assert scope["scope"] == spec["scope"] == "all_frames_current_pick_and_sample"
        sites = scope["sites"]
        assert [role for site in sites for role in site["roles"]] == ["token", "origin"]
        for site in sites:
            for role in site["roles"]:
                assert read(mark, spec[role]) == site["span"], "wrong paint pointer"
        return sites
    except KeyError as error:
        raise AssertionError("missing paint pointer") from error


def pointers(spec, mark, focused):
    real = sites_from(spec, mark, focused)
    moved = {**spec, "from": "/proof/scope", "token": "/written", "origin": "/given"}
    # All old pointers remain reachable, but follow them and the answer is wrong.
    output = dict(focused, paint_scope={}, proof={"scope": read(focused, spec["from"])})
    item = dict(mark, ink={}, written=real[0]["span"], given=real[1]["span"])
    assert sites_from(moved, item, output) == real
    reject("missing paint pointer", sites_from, {**moved, "from": "/proof/missing"}, item, output)
    reject("wrong paint pointer", sites_from, dict(moved, token=moved["origin"]), item, output)


def addresses(site):
    return [(item["frame"], item["path"]) for item in site["readers"]]


def substitute(data, site, name):
    s = site["span"]
    assert spelling(data, s) == site["spelling"]
    return data[:s["start"]] + name.encode() + data[s["end"]:]


def check_change(before, after, expected, name):
    old, new = paints(before), paints(after)
    assert [p[0] for p in old] == [p[0] for p in new]
    changed = [b for a, b in zip(old, new) if a != b]
    colour = {"warp": "#E36C37", "moss": None, "gold": None}[name]
    assert changed == [(key, name, colour) for key in expected]


def expect_scope(data, full, frame, path, focused):
    expected = paint_fields(data, full, frame, path)
    assert focused["paint_scope"] == expected["paint_scope"], "wrong readers"


def trial_error(reply):
    assert reply["schema"] == SCHEMA, "wrong error schema"
    assert set(reply) == {"schema", "ok", "diagnostics"}, "partial paint reply"


class PaintClient(Client):
    def __init__(self, cli, folder):
        super().__init__(cli, folder)
        self.reader, = [r for r in self.readers if "--at" in r["commands"]["inspect"]["flags"]]
        assert self.reader["schema"] == SCHEMA and self.reader["read_only"]
        self.flags = self.reader["commands"]["inspect"]["flags"]
        self.at = self.flags["--at"]
        self.paint = self.at["paint_scope"]
        assert self.paint["collection"] in self.at["path_collections"]

    def invoke(self, verb, *args, source=None, error=None):
        reply = super().invoke(verb, *args, source=source, error=error)
        if error:
            trial_error(reply)
        return reply

    def render(self, data, theme):
        flags = self.reader["commands"]["render"]["flags"]
        assert theme in flags["--theme"]["choices"]
        result = self.exchange("render", "--theme", *ordered(flags["--theme"], THEME=theme),
                               "--width", *ordered(flags["--width"], WIDTH="960"), source=data)
        assert result.returncode == 0 and not result.stderr
        return result.stdout

    def at_path(self, data, number, path, *flags, text=False, error=None):
        args = ordered(self.at, FRAME=str(number), PATH=path)
        tail = ["--text", *ordered(self.flags["--text"])] if text else []
        return self.invoke("inspect", *flags, "--at", *args, *tail, source=data, error=error)

    def focus(self, data, reader, report, frame, path, *flags):
        assert reader == self.reader and available(report, self.at)
        assert report["schema"] == SCHEMA and report["bytes"] == len(data)
        page, = [f for f in read(report, self.at["frames_from"]) if f[self.at["frame_field"]] == frame]
        mark, = [m for m in page[self.paint["collection"]] if m[self.at["path_field"]] == path]
        result = self.at_path(data, frame, path, *flags)
        assert result["schema"] == SCHEMA and result["bytes"] == len(data)
        for key in ("pick", "sample", "words", "decisions", "classification"):
            assert result.get(key) == report.get(key)
        only, = read(result, self.at["frames_from"])
        assert only[self.at["frame_field"]] == frame and only[self.paint["collection"]] == [mark]
        sites_from(self.paint, mark, result)
        expect_scope(data, report, frame, path, result)
        return result


def garden(run):
    file = EXAMPLES / "garden.glide"
    data = file.read_bytes()
    reader, original = run.open(data)
    target = run.paint["example"]
    assert target == "flower.leaf[1].outerLeft"
    result = run.focus(data, reader, original, 2, target)
    mark, = result["frames"][0]["marks"]
    pointers(run.paint, mark, result)
    token, origin = sites_from(run.paint, mark, result)
    left = [(f, f"flower.leaf[{i}].outerLeft") for f, n in enumerate((6, 10, 16), 1) for i in range(n)]
    strokes = [(2, f"flower.leaf[{i}].{part}") for i in range(10)
               for part in ("outerLeft", "outerRight", "bodyLeft", "bodyRight", "veinLeft", "veinRight")]
    assert addresses(token) == left and addresses(origin) == strokes
    assert token["span"] == span(data, "tint", data.index(b"outerLeft ="))
    assert origin["span"] == span(data, "rose", data.index(b"bloom(10,"))
    wrong = deepcopy(result)
    wrong["paint_scope"]["sites"][0]["readers"].reverse()
    reject("wrong readers", expect_scope, data, original, 2, target, wrong)
    text = run.at_path(data, 2, target, text=True)
    assert text.splitlines()[-3:] == [
        "  Paint in this selection, including this mark",
        "    Written tint · line 22, byte 54 · 32 marks (6 in frame 1, 10 in frame 2, 16 in frame 3)",
        "    Supplied rose · line 92, byte 21 · 60 marks in frame 2"]
    prints(run, data, substitute(data, token, "moss"), substitute(data, origin, "moss"), left, strokes)
    for path in ("flower", "flower.leaf[1].tip"):
        assert "paint_scope" not in run.at_path(data, 2, path)
    missing = run.at_path(data, 2, "flower.leaf[10].outerLeft", error="unknown_occurrence")
    reject("wrong error schema", trial_error, dict(missing, schema="glide/1"))
    reject("partial paint reply", trial_error, dict(missing, readers=[]))
    assert run.invoke("inspect", source=data) == original and file.read_bytes() == data


def tied_arguments(run, data, flower, tint, rose):
    """Same line, same spelling and same colour. Only the argument position differs."""
    reader, original = run.open(data)
    edge, halo = f"{flower}.leaf[1].outerLeft", f"{flower}.halo"
    first = run.focus(data, reader, original, 2, edge)["paint_scope"]["sites"]
    last = run.focus(data, reader, original, 2, halo)["paint_scope"]["sites"]
    assert first[0]["spelling"] == tint
    start = data.index(b"bloom(10,")
    assert first[1]["span"] == span(data, rose, start)
    assert last[1]["span"] == span(data, rose, first[1]["span"]["end"])
    assert len(addresses(first[1])) == 60
    assert addresses(last[1]) == [(2, halo), (2, f"{flower}.eye")]
    for site in (first[1], last[1]):
        _, after = run.open(substitute(data, site, "moss"))
        check_change(original, after, addresses(site), "moss")
    return reader, original, first[1]


def same_spelling(run):
    text = (EXAMPLES / "garden.glide").read_text(encoding="utf-8")
    text = text.replace("bloom(10,rose,peach,butter)", "bloom(10,rose,peach,rose)")
    tied_arguments(run, text.encode(), "flower", "tint", "rose")
    text = text.replace("tint", "pigment").replace("rose", "ruby").replace("flower", "bouquet")
    text = text.replace('"MOON HOUSE"', '"CAFÉ"').replace("\n", "\n# Más · ruby\n", 1)
    data = ("\ufeff" + text.rstrip("\n").replace("\n", "\r\n")).encode()
    reader, original, first = tied_arguments(run, data, "bouquet", "pigment", "ruby")
    direct, = run.focus(data, reader, original, 2, "studio")["paint_scope"]["sites"]
    assert direct["roles"] == ["token", "origin"] and addresses(direct) == [(2, "studio")]
    assert direct["span"] == span(data, "plum", data.index('"CAFÉ"'.encode(), data.index(b"bloom(10,")))
    run.invoke("check", source=substitute(data, first, "undeclared"), error="unknown_paint")


def crossing(run):
    data = (EXAMPLES / "weave.glide").read_bytes().replace(b"NW = crossing(warp,", b"NW = crossing(weft,")
    reader, full = run.open(data)
    start = data.index(b"NW = crossing(")
    for paths in (["NW.through"], ["NW.before", "NW.after"]):
        result = run.focus(data, reader, full, 1, paths[0])
        _, site = result["paint_scope"]["sites"]
        expected = [(1, path) for path in paths]
        assert addresses(site) == expected and site["span"] == span(data, "weft", start)
        _, after = run.open(substitute(data, site, "warp"))
        check_change(full, after, expected, "warp")
        start = site["span"]["end"]


def item_limit(run):
    # 64 calls plus 960 marks. The 1,025th item must fail before any report.
    dots = "".join(f" d{i} = circle (5,5) radius 1 fill tone\n" for i in range(15))
    data = ("glide trial 1\npart cog(tone paint) {\n" + dots + "}\nframe 10 10 fill paper {\n"
            " repeat j in 64 {\n  group = cog(moss)\n }\n}\nsay \"Printed dots.\"").encode()
    reader, whole = run.open(data)
    assert reader["max_expanded_items"] == 1024
    result = run.focus(data, reader, whole, 1, "group[17].d7")
    written, supplied = result["paint_scope"]["sites"]
    assert addresses(written) == [(1, f"group[{i}].d7") for i in range(64)]
    assert addresses(supplied) == [(1, f"group[{i}].d{j}") for i in range(64) for j in range(15)]
    more = data.replace(b"}\nsay", b" spare = circle (5,5) radius 1 fill moss\n}\nsay")
    run.at_path(more, 1, "group[17].d7", error="limit_items")


def choices(run):
    data = (EXAMPLES / "field-guide.glide").read_bytes()
    reader, initial = run.open(data)
    pick = run.flags["--pick"]
    for key, n in (("dawn", 5), ("noon", 6), ("dusk", 7)):
        row = select(initial, pick, key)
        full = run.invoke("inspect", *row, source=data)
        assert read(full, pick["initial_from"]) == "noon" and read(full, pick["selected_from"]) == key
        path = "animal.arm[0].base"
        answer = run.focus(data, reader, full, 1, path, *row)
        site, = answer["paint_scope"]["sites"]
        assert site["roles"] == ["token", "origin"] and site["spelling"] == "reef"
        assert addresses(site) == [(1, f"animal.arm[{i}].base") for i in range(n)]
        assert f"Direct reef · line 20, byte 37 · {n} marks in frame 1" in run.at_path(data, 1, path, *row, text=True)
    run.at_path(data, 1, "animal.arm[5].base", *select(initial, pick, "dawn"), error="unknown_occurrence")
    assert run.invoke("inspect", source=data) == initial
    missing = (EXAMPLES / "lock-report.glide").read_bytes().replace(b"wait  4 4", b"wait  4 _")
    run.open(missing)
    hidden = run.at_path(missing, 1, "answer")
    assert "paint_scope" not in hidden and hidden["frames"][0]["marks"] == []
    run.at_path(missing, 1, "answer.coin", error="unknown_occurrence")


def covered_sources():
    before = b"""glide trial 1
drive sun = 0 in 0..1 step 1
test shown = sun == 1
part leaf(tone paint) {
 dot = circle (0,0) radius 2 fill tone
}
part wrap(p paint) {
 inner = leaf(p) at (0,0)
}
frame 40 40 fill paper {
 first = wrap(teal) at (10,20)
 second = if shown then wrap(teal) at (30,20) else wrap(teal) at (30,20)
 cover = circle (30,20) radius 5 fill ink
}
say "Sun {sun}."
"""
    return before, before.replace(b"else wrap(teal)", b"else wrap(gold)")


def covered(run):
    data, changed = covered_sources()
    reader, initial = run.open(data)
    sample = run.flags["--sample"]
    assert available(initial, sample)
    driver = read(initial, sample["name_from"])
    path = "second.inner.dot"
    for value, branch in (("0", b"else wrap("), ("1", b"then wrap(")):
        flags = ["--sample", *ordered(sample, NAME=driver, VALUE=value)]
        current = run.invoke("inspect", *flags, source=data)
        focus = run.focus(data, reader, current, 1, path, *flags)
        token, origin = focus["paint_scope"]["sites"]
        assert addresses(token) == [(1, "first.inner.dot"), (1, path)]
        assert addresses(origin) == [(1, path)] and origin["span"] == span(data, "teal", data.index(branch))
        copy = substitute(data, origin, "gold")
        assert (copy == changed) == (value == "0")
        run.open(copy)
        check_change(current, run.invoke("inspect", *flags, source=copy), [(1, path)], "gold")
        if value == "1":
            assert run.invoke("inspect", *flags, source=changed) == current


def verify(cli):
    with tempfile.TemporaryDirectory(prefix="glide-paint-") as folder:
        run = PaintClient(cli, Path(folder))
        garden(run)
        same_spelling(run)
        crossing(run)
        item_limit(run)
        choices(run)
        covered(run)
        print(f"PASS  {run.calls} calls, 32 outlines, 60 strokes, 50 with a local paint and 16 SVGs.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_paint_scope.py PATH_TO_GLIDE.")
    verify(Path(sys.argv[1]).resolve())
