"""What must be true of a drawing for each answer in examples/README.md.

The guide (issue #67) holds the questions, files, settings and answers. This
module says, for each sentence of an answer, what the CLI has to report. The
sentences stand here again so that a changed sentence needs a changed fact.
check_examples.py runs them and shows that they tell one drawing from another.

A fact is a reading and a test. ROW is the setting of the row, OPEN is the file
as written, and any other text is a further setting of the same file. A test
gets the report without the names and values that merely repeat the request.
"""

ROW, OPEN = "the setting of the row", ""


def words(report):
    """The caption, in the words that a reader sees."""
    if "panels" in report:
        return " ".join(p["text"] for p in report["panels"] if p["kind"] == "caption")
    return report["caption"]


def marks(report, frame=0):
    """The marks of one drawing by their path."""
    if "panels" in report:
        items = [p for p in report["panels"] if p["kind"] == "drawing"][frame]["elements"]
    else:
        items = report["frames"][frame]["marks"]
    named = {m["path"] if "path" in m else m["name"]: m for m in items if m.get("path") or m.get("name")}
    return named


def fact(report, name):
    """An input or value of a glide 1 file."""
    found, = [b for b in report["bindings"] if b["name"] == name]
    return found


def cell(report, key, column):
    """A recorded value, or None where the file records nothing."""
    row, = [r for r in report["table"]["rows"] if r["key"] == key]
    found, = [c for c in row["cells"] if c["column"] == column]
    return found["value"]


def term(report, name):
    """A calculated value of a model."""
    found, = [t for t in report["sample"]["terms"] if t["name"] == name]
    return found["value"]


def links(report):
    """The arrows of a graph, each as the names of its two ends."""
    graph, = report["panels"]
    return [(".".join(e["from"]), ".".join(e["to"])) for e in graph["edges"]]


def leads_to(report, name):
    return {a for a, b in links(report) if b == name}


def follows(report, name):
    return {b for a, b in links(report) if a == name}


def ends(report, path):
    """The two named points that an arrow joins."""
    return [link["path"] for link in marks(report)[path]["links"]]


def seen_part(report, path):
    """A conditional part that is drawn in this reading."""
    return any(b["path"] == path and b["drawn"] for b in report["frames"][0]["branches"])


def seats(report, table):
    return sum(p.startswith(table) and p.endswith(".seat") for p in marks(report))


ANSWERS = {
    "Does the tide cover the pier?": [
        # The sea is drawn after the deck, and y grows downwards.
        ("Yes, at 4.5 m.",
         (ROW, lambda r: fact(r, "tide")["value"] == "4.5"
          and marks(r)["sea"]["a"]["y"] < marks(r)["deck"]["a"]["y"]
          and list(marks(r)).index("deck") < list(marks(r)).index("sea"))),
        ("At 2 m the deck is above the water.",
         (OPEN, lambda r: fact(r, "tide")["value"] == "2"
          and marks(r)["deck"]["b"]["y"] < marks(r)["sea"]["a"]["y"])),
    ],
    "Which scene owns the east reading?": [
        ("The scene `later` owns it and says 5 m.",
         (ROW, lambda r: (fact(r, "east")["owner"], fact(r, "east")["original"], fact(r, "east")["unit"])
          == ("later", "5", "m"))),
        ("The preview shows 4 m.", (ROW, lambda r: words(r) == "East 4 m. West 1 m.")),
    ],
    "Does moving west change east?": [
        ("No.", (ROW, lambda r: fact(r, "east")["value"] == fact(r, "east")["original"])),
        ("West falls to 0 m and east stays at 5 m.",
         (ROW, lambda r: words(r) == "East 5 m on the left. West 0 m on the right."),
         ("--scene later", lambda r: words(r) == "East 5 m on the left. West 1 m on the right.")),
    ],
    "Can a stem and its bud follow one measurement?": [
        ("Yes.", (ROW, lambda r: marks(r)["stem"]["uses"] == marks(r)["bud"]["uses"] == ["height"])),
        ("At 7 cm the stem still ends in the middle of the bud.",
         (ROW, lambda r: words(r) == "The shoot is 7 cm tall."
          and marks(r)["stem"]["b"] == marks(r)["bud"]["centre"])),
    ],
    "What changes after one more delivery?": [
        # An empty strip covers the squares that are not filled. One square is 25.2 wide.
        ("One more square is filled.",
         (OPEN, lambda r: abs(marks(r)["remaining"]["a"]["x"] - (10 + 7 * 25.2)) < 1e-9),
         (ROW, lambda r: abs(marks(r)["remaining"]["a"]["x"] - (10 + 8 * 25.2)) < 1e-9)),
        ("The words go from 7 of 10 to 8 of 10.",
         (OPEN, lambda r: words(r).startswith("7 of 10 ")),
         (ROW, lambda r: words(r).startswith("8 of 10 "))),
    ],
    "What comes between seed and tree?": [
        ("The sprout.", (ROW, lambda r: links(r) == [("seed", "sprout"), ("sprout", "tree")])),
    ],
    "Can two threads share a loom?": [
        ("Yes.", (ROW, lambda r: len(leads_to(r, "loom")) == 2)),
        ("Warp and weft both lead to one loom, and the loom leads to the cloth.",
         (ROW, lambda r: leads_to(r, "loom") == {"warp", "weft"} and follows(r, "loom") == {"cloth"})),
    ],
    "Which tests wait for the same build?": [
        ("The browser and the database tests.",
         (ROW, lambda r: follows(r, "build") == {"browser", "database"})),
    ],
    "What does a lint step add to those tests?": [
        ("One step and two arrows, from build to lint and from lint to ready.",
         (ROW, lambda r: [e for e in links(r) if "lint" in e] == [("build", "lint"), ("lint", "ready")]
          and [e for e in links(r) if "lint" not in e] == [
              ("push", "build"), ("build", "browser"), ("browser", "ready"),
              ("build", "database"), ("database", "ready")])),
    ],
    "At which reading is the upper gate first open?": [
        ("At minute 5.",
         (ROW, lambda r: words(r) == "At 5 min the chamber reads 4 m. Gates — Upper open."
          and [row["key"] for row in r["table"]["rows"] if cell(r, row["key"], "gates") == "Upper open"] == ["go"])),
        ("At minute 4 both gates are shut.",
         ("--pick now wait", lambda r: words(r) == "At 4 min the chamber reads 4 m. Gates — Both shut.")),
        ("The water is at 4 m both times.",
         (ROW, lambda r: cell(r, "wait", "level") == cell(r, "go", "level") == "4")),
    ],
    "How tall was the plant when it leaned?": [
        ("13 cm, on day 10.",
         (ROW, lambda r: words(r) == "Basil · day 10. Height 13 cm. Leans to the light.")),
    ],
    "How can one petal make three flowers?": [
        ("It repeats 6, 10 and 16 times and gets narrower each time.",
         (ROW, lambda r: [{(i["part"], i["count"], i["stretch_x"]) for i in f["instances"] if i["part"] == "petal"}
                          for f in r["frames"]] == [{("petal", n, 6 / n)} for n in (6, 10, 16)])),
    ],
    "Can two wheels with eight vanes have different reaches?": [
        ("Yes.", (ROW, lambda r: cell(r, "dune", "vanes") == cell(r, "kiln", "vanes") == "8")),
        ("South dune reaches 52 cm and Old kiln 49 cm.",
         (ROW, lambda r: words(r).startswith("South dune. This wheel has 8 vanes. The recorded reach is 52 cm.")),
         (OPEN, lambda r: words(r).startswith("Old kiln. This wheel has 8 vanes. The recorded reach is 49 cm."))),
    ],
    "Which thread passes over the other?": [
        ("The warp at NW and SE, the weft at NE and SW.",
         (ROW, lambda r: [marks(r)[k + ".through"]["ink"]["name"] for k in ("NW", "SE", "NE", "SW")]
          == ["warp", "warp", "weft", "weft"] and "table" not in r)),
    ],
    "Can a stitch and a sentence follow the same record?": [
        ("Yes.", (ROW, lambda r: cell(r, "NE", "upper") == "weft")),
        ("At NE the weft lies on top and the words say weft.",
         (ROW, lambda r: marks(r)["NE.through"]["ink"]["name"] == "weft"
          and "Selected upper thread — weft." in words(r))),
    ],
    "Which arrow still points to the same spot?": [
        ("The one from the loom to the cloth.",
         (ROW, lambda r: ends(r, "draw") == ["loom.exit", "cloth.edge"])),
        ("Its tip stays at `cloth.edge`.",
         (OPEN, lambda r: marks(r)["draw"]["b"] == {"x": 254, "y": 106}
          and [marks(r)[p]["b"]["y"] for p in ("feed", "pass")] == [72, 116]),
         (ROW, lambda r: marks(r)["draw"]["b"] == {"x": 254, "y": 106}
          and [marks(r)[p]["b"]["y"] for p in ("feed", "pass")] == [96, 140])),
    ],
    "Where does the rain from the roof go?": [
        ("From the roof into the tank, and from `tank.tap` to `bed.inlet`.",
         (ROW, lambda r: ends(r, "gather") == ["roof.gutter", "tank.west"]
          and ends(r, "water") == ["tank.tap", "bed.inlet"])),
    ],
    "Which Review comes after Pack?": [
        ("Step 4, the mark `title4`.",
         (ROW, lambda r: [marks(r)[f"title{n}"]["text"] for n in (3, 4)] == ["Pack", "Review"]
          and marks(r)["title3"]["at"]["y"] < marks(r)["title4"]["at"]["y"])),
        ("The other Review is step 2.",
         (ROW, lambda r: [p for p, m in marks(r).items() if m.get("text") == "Review"] == ["title2", "title4"])),
    ],
    "Can a task have no list?": [
        ("No.", (ROW, lambda r: marks(r)["listCount"]["text"] == "1"
                 and ends(r, "listCount") == ["list.left"])),
        ("Each task belongs to exactly one list, but a list can have no tasks.",
         (ROW, lambda r: marks(r)["taskCount"]["text"] == "0..*" and ends(r, "taskCount") == ["task.right"]
          and words(r) == "Each task belongs to exactly one list. A list can have zero or more tasks.")),
    ],
    "Which Held goes back to the caller?": [
        ("The mark `reply`, from Store to Desk.",
         (ROW, lambda r: ends(r, "reply") == ["store.reply", "desk.reply"]
          and marks(r)["replyLabel"]["text"] == "reply Held" and ends(r, "call") == ["desk.call", "store.call"])),
        ("The other one is a signal to Bay.",
         (ROW, lambda r: ends(r, "signal") == ["store.signal", "bay.signal"]
          and marks(r)["signalLabel"]["text"] == "signal Held")),
    ],
    "Which number follows the water?": [
        ("The label “Rain 7 cm”.",
         (ROW, lambda r: marks(r)["rain"]["text"] == "Rain 7 cm" and marks(r)["water"]["a"]["y"] == 42)),
        ("The text “4 marks” does not change.",
         (ROW, lambda r: marks(r)["marks"]["text"] == "4 marks"),
         (OPEN, lambda r: marks(r)["marks"]["text"] == "4 marks")),
    ],
    "Where is the slider after a partial turn?": [
        ("About 7.06 units to the right of the hub.",
         (ROW, lambda r: abs(term(r, "slider") - 7.06) < 0.005)),
        ("The rod is still 5 units long.", (ROW, lambda r: term(r, "rod") == 5)),
    ],
    "How far to the right does the lantern swing?": [
        ("2.5 m, with an arm of 5 m at 30°.",
         (ROW, lambda r: abs(term(r, "reach") - 2.5) < 1e-9 and term(r, "arm") == 5 and term(r, "cue") == 30)),
    ],
    "When do both test suites finish together?": [
        ("At minute 14, when the browser tests take 11 minutes.",
         (ROW, lambda r: term(r, "browser") == 11 and term(r, "finish") == 14
          and marks(r)["newWeb"]["b"]["x"] == marks(r)["newData"]["b"]["x"] == 184 + 14 * 44)),
        ("With 6 minutes the pipeline still takes 14.",
         (OPEN, lambda r: term(r, "browser") == 6 and term(r, "finish") == 14
          and marks(r)["newWeb"]["b"]["x"] < marks(r)["newData"]["b"]["x"])),
    ],
    "Can the rope just reach across 46 m?": [
        ("Perhaps.", (ROW, lambda r: r["classification"]["result"] == "some")),
        ("Its length is between 38 m and 46 m.",
         (ROW, lambda r: "from 38 m to 46 m." in words(r) and "River span 46 m." in words(r))),
        ("The rope `bank` ends at 45 m and cannot.",
         ("--pick view bank --sample span 46",
          lambda r: r["classification"]["result"] == "none" and "from 38 m to 45 m." in words(r))),
    ],
    "Can the sage reach 15 cm?": [
        ("No.", (ROW, lambda r: r["classification"]["result"] == "none")),
        ("Its height is between 10 cm and 14 cm.",
         (ROW, lambda r: "from 10 cm to 14 cm." in words(r) and "Growth goal 15 cm." in words(r))),
    ],
    "Which kite heights reach the ribbon?": [
        ("Those from 42 m to 45 m.",
         (ROW, lambda r: r["classification"]["result"] == "some" and r["classification"]["operator"] == ">="
          and words(r).endswith("Ribbon at 42 m."))),
        ("At the park the kite flies between 38 m and 45 m.",
         (ROW, lambda r: [cell(r, "park", c) for c in ("low", "high")] == ["38", "45"]
          and "lower bound 38 m · upper bound 45 m." in words(r))),
    ],
    "Which limit is missing for the faded dye?": [
        ("The lower one.", (ROW, lambda r: r["classification"]["result"] == "missing"
                            and cell(r, "faded", "low") is None)),
        ("The upper limit is 46 cm.",
         (ROW, lambda r: "Lower bound not recorded, upper bound 46 cm." in words(r))),
    ],
    "Which place has no count?": [
        ("Well is not recorded.",
         (ROW, lambda r: cell(r, "today", "well") is None and "Well not recorded." in words(r))),
        ("Pond has a count, and it is 0.",
         (ROW, lambda r: cell(r, "today", "pond") == "0" and "Pond 0," in words(r))),
    ],
    "Can ten trays take all 100 tarts?": [
        ("Not at 49 cm.", (ROW, lambda r: "49 cm deep." in words(r) and seen_part(r, "warning"))),
        ("The top row sticks out by 1 cm and only 90 fit.",
         (ROW, lambda r: words(r).endswith("The top row sticks out by 1 cm. Ten trays carry only 90 tarts.")),
         (OPEN, lambda r: words(r).endswith("Ten trays carry all 100 tarts."))),
    ],
    "Which arrangement seats fourteen?": [
        ("One row of six tables.",
         (ROW, lambda r: seats(r, "b") == 14 and marks(r)["rightCount"]["text"] == "14 seats"
          and len({i["origin"]["y"] for i in r["frames"][0]["instances"] if i["path"].startswith("bTable")}) == 1)),
        ("Two rows seat 10.",
         (ROW, lambda r: seats(r, "a") == 10 and marks(r)["leftCount"]["text"] == "10 seats")),
    ],
    "Does Omar say how they travelled out?": [
        ("He only denies the ferry.",
         (ROW, lambda r: words(r).startswith("Ferry on the way out?")
          and words(r).endswith("Omar — No ferry on the way out.")
          and not seen_part(r, "crossing") and not seen_part(r, "footpath"))),
        ("For the way `back` he is not recorded at all.",
         ("--pick leg back --sample speaker 1",
          lambda r: words(r).endswith("Omar — not recorded") and cell(r, "back", "omar") is None)),
    ],
    "Who reports a blue arc at dusk?": [
        ("Ren.", (ROW, lambda r: words(r) == "A blue arc at dusk? Ren — Yes — a blue arc!" and seen_part(r, "arch"))),
        ("In the record `duskMira` Mira denies it and the sky stays empty.",
         ("--pick plate duskMira", lambda r: words(r) == "A blue arc at dusk? Mira — No, I didn't see an arc."
          and not seen_part(r, "arch") and not seen_part(r, "band"))),
    ],
    "What did the observer leave out?": [
        ("The diameter and the note.",
         (ROW, lambda r: [cell(r, "noon", c) for c in ("diameter", "note")] == [None, None]
          and words(r).count("not recorded") == 2)),
        ("Six arms and kelp are recorded.",
         (ROW, lambda r: words(r).startswith("Sea star with 6 arms.") and "Ground — Kelp." in words(r)
          and sum(p.endswith(".point") for p in marks(r)) == 6)),
    ],
    "Did the gate open later at the same level?": [
        ("Yes.", (ROW, lambda r: words(r).endswith(
            "Yes. The level matches and the gate changes from shut to open."))),
        ("It was shut at 4 min and open at 5 min, both at 4 m.",
         (ROW, lambda r: words(r).startswith("Selected visit — 5 min, 4 m, gate open.")),
         ("--pick visit wait", lambda r: words(r).startswith("Selected visit — 4 min, 4 m, gate shut."))),
    ],
}
