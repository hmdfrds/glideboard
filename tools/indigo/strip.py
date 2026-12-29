"""An author starting from the question alone chose a different position and scale."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

from check_art_svg import NS, page
from check_choices import check_table as check_records
from check_conditions import span
from check_questions import check_table, expected, reject
from check_sampling import trace
from .readings import CLASSES, replace


EN = ("Seam {seam}. Indigo reach has lower limit {record.low} and upper limit {record.high}. "
      "Touch counts. Follow the dashed stitch. The wavy borders decorate the cloth.")
MS = ("Jahitan berada pada tanda {seam}. Garis putus-putus menunjukkan kedudukan jahitan itu. "
      "Setiap senggatan pada pembaris mewakili satu sentimeter. Had bawah resapan pewarna nila "
      "ialah {record.low} dan had atasnya ialah {record.high}. Sentuhan tepat pada jahitan pun "
      "dikira. Corak beralun di tepi kain hanyalah hiasan. Jika satu bacaan hilang, kita perlu "
      "mendapatkannya semula sebelum meminta cadangan.")


def refusal(run, data, code, *args):
    p = run.invoke(data, run.cli, "inspect", run.path, *args)
    assert p.returncode == 1 and not p.stdout and set(run.folder.iterdir()) == {run.path}
    result = json.loads(p.stderr)
    assert result["schema"] == "glide-trial/1" and result["ok"] is False
    assert "frames" not in result and "comparison" not in result
    issue = result["diagnostics"][0]
    assert issue["code"] == code, issue
    return issue


def pointer(frame, x):
    foot, = (a for a in frame["anchors"] if a["path"] == "needle.foot")
    assert foot["position"] == dict(x=x, y=106)
    tips = [m["b"] for m in frame["marks"] if m["path"] in ("needle.left", "needle.right")]
    assert tips == [foot["position"]] * 2, "strip pointer misses the foot"


def strip(run, data, words, key, value, x, answer):
    args = ("--pick", "record", key, "--sample", "seam", str(value))
    r = run.inspect(data, *args)
    assert r["pick"] == dict(name="record", initial="full", key=key)
    check_records(data, r, "cloth", dict(low="cm?", high="cm"), {"full": ("38", "46"), "faded": ("_", "46")})
    q = r["classification"]
    assert q["name"] == "contact" and q["result"] == answer
    assert q["input"]["value"] == str(value) and q["input"]["unit"] == "cm"
    assert q["operator"] == ">=" and q["inclusive"] is True
    low = "not recorded" if key == "faded" else "38 cm"
    assert r["caption"] == words.replace("{seam}", f"{value} cm").replace(
        "{record.low}", low).replace("{record.high}", "46 cm")
    parts = [w for w in r["words"] if "term" in w or "cell" in w]
    assert [w["text"] for w in parts] == [f"{value} cm", low, "46 cm"]
    cells = next(row["cells"] for row in r["table"]["rows"] if row["key"] == key)
    for c, word in zip(cells, parts[1:]):
        name = c["column"]
        assert word["cell"] == q[name]["cell"] == dict(key=key, column=name, span=c["span"])
        assert all(q[name][field] == c[field] for field in ("kind", "unit", "value")), "wrong bound"
    terms = trace(data, r)
    assert terms["seam"]["value"] == value and terms["x"]["value"] == x
    frame, = r["frames"]
    pointer(frame, x)
    labels = [(m["text"], m["at"]["x"]) for m in frame["marks"] if m["kind"] == "text"]
    assert labels == [("38", 36), ("42", 132), ("47", 252)]

    if value != 42:
        return
    for width, theme in ((320, "light"), (960, "dark")):
        svg = run.render(data, args, width, theme)
        page(svg, r, width, theme)
        caption = ET.fromstring(svg).findall(f"{NS}text[@font-size='18']")
        assert "".join(line.text for line in caption) == r["caption"]
    if key == "faded":
        refusal(run, data, "missing_evidence", *args, "--compare", "contact", "change")
        return
    for goal, nearest in (("change", "38"), ("all", "38"), ("none", "47")):
        report = run.inspect(data, *args, "--compare", "contact", goal)
        prediction = expected("42", goal, [nearest], CLASSES)
        prediction.update(name="contact", drive="seam", unit="cm")
        check_table(report, prediction)


def check_strip(run):
    path = Path(__file__).with_name("strip.glide")
    original = path.read_bytes()
    # Isolate the first draft's unit error without changing anything else.
    wrong = replace(original, b"stitch() at (x,0)", b"stitch() at (seam,0)")
    failure = refusal(run, wrong, "formula_unit")
    assert failure["span"] == span(wrong, "seam", wrong.index(b"needle ="))
    # The anchor stays at 42 while both lines point at 43.
    tip = b"(0,106) stroke ink"
    assert original.count(tip) == 2
    moved = original.replace(tip, b"(24,106) stroke ink")
    reject("strip pointer misses the foot", pointer, run.inspect(moved)["frames"][0], 132)
    for data, words in ((original, EN), (replace(original, EN.encode(), MS.encode()), MS)):
        for value, x, answer in ((38, 36, "all"), (42, 132, "some"), (46, 228, "some"), (47, 252, "none")):
            strip(run, data, words, "full", value, x, answer)
            strip(run, data, words, "faded", value, x, "missing")
    assert path.read_bytes() == original
