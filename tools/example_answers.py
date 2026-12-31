"""How a report of the built CLI answers each question in examples/README.md.

The guide (issue #67) holds the questions, files, settings and answers. Here
each sentence of an answer has a blank for every number, also in words from two
to twelve, every name in code and yes or no. A reading fills the blanks from
the report, so the program and not this file says what the guide has to say.
check_examples.py compares the two.

A reading is a setting and a function. ROW is the setting of the row, OPEN is
the file as written, and any other text is a further setting of the same file.
The function returns the words for its blanks, or True for a sentence without
blanks. False, or a mark that is not there, means that the report does not
support the sentence. A report comes without the values that repeat the request.
"""
from collections import Counter
from math import asin, degrees, hypot
import re

ROW, OPEN = "the setting of the row", ""


def words(report):
    """The caption, in the words that a reader sees."""
    if "panels" in report:
        return " ".join(p["text"] for p in report["panels"] if p["kind"] == "caption")
    return report["caption"]


def told(report, pattern):
    """The groups of a pattern in the caption."""
    match = re.search(pattern, words(report))
    if not match:
        raise LookupError(pattern)
    return match.groups()


def given(condition, *values):
    """The words for the blanks, if the drawing meets the rest of the sentence."""
    return bool(condition) and values


def yes(condition):
    return "Yes" if condition else "No"


NUMBERS = "one two three four five six seven eight nine ten eleven twelve".split()


def spelled(count):
    """A small count in words. A count beyond the list supports no sentence."""
    return dict(enumerate(NUMBERS, 1))[count]


def num(value):
    """A measured length or angle as the guide writes it."""
    return f"{round(value, 2):g}"


def marks(report):
    """The marks of the first drawing by their path."""
    if "panels" in report:
        drawing, *_ = [p for p in report["panels"] if p["kind"] == "drawing"]
        return {m["name"]: m for m in drawing["elements"] if m.get("name")}
    return {m["path"]: m for m in report["frames"][0]["marks"]}


def length(line):
    """How long a line is drawn, in the units of its frame."""
    return hypot(line["b"]["x"] - line["a"]["x"], line["b"]["y"] - line["a"]["y"])


def fact(report, name):
    """An input or value of a glide 1 file."""
    found, = [b for b in report["bindings"] if b["name"] == name]
    return found


def cells(report, key):
    """A record by its columns. A value that the file does not record is None."""
    row, = [r for r in report["table"]["rows"] if r["key"] == key]
    return {c["column"]: c["value"] for c in row["cells"]}


def record(report):
    """The key of the record that the caption takes its values from."""
    key, = {w["cell"]["key"] for w in report["words"] if w.get("cell")}
    return key


def links(report):
    """The arrows of a graph, each as the names of its two ends."""
    graph, = report["panels"]
    return [(".".join(e["from"]), ".".join(e["to"])) for e in graph["edges"]]


def leads_to(report, name):
    return {a for a, b in links(report) if b == name}


def follows(report, name):
    return {b for a, b in links(report) if a == name}


def ends(report, path):
    """The named points that an arrow joins or a label stands at."""
    return [link["path"] for link in marks(report)[path]["links"]]


def owners(report, path):
    """The parts that an arrow joins."""
    return [end.split(".")[0] for end in ends(report, path)]


def seen_part(report, path):
    """A conditional part that is drawn in this reading."""
    return any(b["path"] == path and b["drawn"] for b in report["frames"][0]["branches"])


def on_top(report, thread):
    """The crossings where this thread covers the other."""
    return [k for k in ("NW", "NE", "SW", "SE") if marks(report)[k + ".through"]["ink"]["name"] == thread]


def petals(report):
    """How often each flower repeats the petal, and how wide the petal is."""
    return [petal for f in report["frames"]
            for petal in {(i["count"], i["stretch_x"]) for i in f["instances"] if i["part"] == "petal"}]


def seats(report, group):
    return sum(p.startswith(group) and p.endswith(".seat") for p in marks(report))


def table_rows(report, group):
    """How many tables stand in each row."""
    tables = [i for i in report["frames"][0]["instances"] if re.fullmatch(group + r"Table\d", i["path"])]
    return sorted(Counter(i["origin"]["y"] for i in tables).values())


def filled_squares(report):
    # An empty strip covers the squares that are not filled. One square is 25.2 wide.
    return round((marks(report)["remaining"]["a"]["x"] - 10) / 25.2, 6)


def visit(report):
    minute, level, gate = told(report, r"^Selected visit — (\S+) min, (\S+) m, gate (\w+)\.")
    return gate, minute, level


# What a classification says about a question that begins with "Can".
CAN = {"all": "Yes", "some": "Perhaps", "none": "No"}

ANSWERS = {
    "Does the tide cover the pier?": [
        # The sea is drawn after the deck, and y grows downwards.
        ("{}, at {} m.",
         (ROW, lambda r: given(list(marks(r)).index("deck") < list(marks(r)).index("sea"),
                               yes(marks(r)["sea"]["a"]["y"] < marks(r)["deck"]["a"]["y"]),
                               *told(r, r"^The tide at Gull Point is (\S+) m\.$")))),
        ("At {} m the deck is above the water.",
         (OPEN, lambda r: given(marks(r)["deck"]["b"]["y"] < marks(r)["sea"]["a"]["y"],
                                *told(r, r"^The tide at Gull Point is (\S+) m\.$")))),
    ],
    "Does the east gauge read something else later?": [
        ("{}.", (ROW, lambda r: [yes(not fact(r, "east")["inherited"])])),
        ("It reads {} m at first and {} m in the scene `{}`.",
         (OPEN, lambda r: told(r, r"^East (\S+) m\. West 1 m\.$")),
         (ROW, lambda r: (fact(r, "east")["original"], fact(r, "east")["owner"]))),
        ("The preview shows {} m.", (ROW, lambda r: told(r, r"^East (\S+) m\. West 1 m\.$"))),
    ],
    "Does moving west change east?": [
        ("{}.", (ROW, lambda r: [yes(fact(r, "east")["value"] != fact(r, "east")["original"])])),
        ("West falls to {} m and east stays at {} m.",
         (ROW, lambda r: told(r, r" West (\S+) m on the right\.$")),
         (ROW, lambda r: told(r, r"^East (\S+) m on the left\. ")),
         ("--scene later", lambda r: words(r) == "East 5 m on the left. West 1 m on the right.")),
    ],
    "Can a stem and its bud follow one measurement?": [
        ("{}.", (ROW, lambda r: [yes(marks(r)["stem"]["uses"] == marks(r)["bud"]["uses"] == ["height"])])),
        ("At {} cm the stem still ends in the middle of the bud.",
         (ROW, lambda r: given(marks(r)["stem"]["b"] == marks(r)["bud"]["centre"],
                               *told(r, r"^The shoot is (\S+) cm tall\.$")))),
    ],
    "What changes after one more delivery?": [
        ("One more square is filled.",
         (OPEN, lambda r: filled_squares(r) == 7), (ROW, lambda r: filled_squares(r) == 8)),
        ("The words go from {} of {} to {} of {}.",
         (OPEN, lambda r: told(r, r"^(\d+) of (\d+) ")), (ROW, lambda r: told(r, r"^(\d+) of (\d+) "))),
    ],
    "What comes between seed and tree?": [
        ("The {}.", (ROW, lambda r: given(len(links(r)) == 2, *(follows(r, "seed") & leads_to(r, "tree"))))),
    ],
    "Can two threads share a loom?": [
        ("{}.", (ROW, lambda r: [yes(len(leads_to(r, "loom")) == 2)])),
        ("{} both lead to one loom, and the loom leads to the {}.",
         (ROW, lambda r: (" and ".join(sorted(leads_to(r, "loom"))).capitalize(), *follows(r, "loom")))),
    ],
    "Which tests wait for the same build?": [
        ("The {} and the {} tests.", (ROW, lambda r: sorted(follows(r, "build")))),
    ],
    "What does a lint step add to those tests?": [
        ("One step and {} arrows, from {} to {} and from {} to {}.",
         (ROW, lambda r: given([e for e in links(r) if "lint" not in e] == [
             ("push", "build"), ("build", "browser"), ("browser", "ready"), ("build", "database"), ("database", "ready")],
             spelled(sum("lint" in e for e in links(r))), *(name for e in links(r) if "lint" in e for name in e)))),
    ],
    "At which reading is the upper gate first open?": [
        ("At minute {}.",
         (ROW, lambda r: given([row["key"] for row in r["table"]["rows"]
                                if cells(r, row["key"])["gates"] == "Upper open"] == ["go"],
                               *told(r, r"^At (\S+) min the chamber reads \S+ m\. Gates — Upper open\.$")))),
        ("At minute {} both gates are shut.",
         ("--pick now wait", lambda r: told(r, r"^At (\S+) min the chamber reads \S+ m\. Gates — Both shut\.$"))),
        ("The water is at {} m both times.",
         (ROW, lambda r: given(cells(r, "wait")["level"] == cells(r, "go")["level"], cells(r, "go")["level"]))),
    ],
    "How tall was the plant when it leaned?": [
        ("{} cm, on day {}.",
         (ROW, lambda r: told(r, r" Height (\S+) cm\. Leans to the light\.$")),
         (ROW, lambda r: told(r, r"^Basil · day (\d+)\. "))),
    ],
    "How can one petal make three flowers?": [
        ("It repeats {}, {} and {} times and gets narrower each time.",
         (ROW, lambda r: given(len({w for _, w in petals(r)}) == 3
                               and petals(r) == sorted(petals(r), key=lambda petal: -petal[1]),
                               *(n for n, _ in petals(r))))),
    ],
    "Can two wheels with eight vanes have different reaches?": [
        ("{}.", (ROW, lambda r: [yes(cells(r, "dune")["vanes"] == cells(r, "kiln")["vanes"] == "8"
                                     and cells(r, "dune") != cells(r, "kiln"))])),
        ("{} reaches {} cm and {} {} cm.",
         *[(setting, lambda r: told(r, r"^([^.]+)\. This wheel has 8 vanes\. The recorded reach is (\S+) cm\."))
           for setting in (ROW, OPEN)]),
    ],
    "Which thread passes over the other?": [
        ("The warp at {} and {}, the weft at {} and {}.",
         (ROW, lambda r: given("table" not in r, *on_top(r, "warp"), *on_top(r, "weft")))),
    ],
    "Can a stitch and a sentence follow the same record?": [
        # The condition of the stitch at NE has to read the record NE.
        ("{}.", (ROW, lambda r: [yes([c["left"]["cell"]["key"] for d in r["decisions"] if d["name"] == "northeast"
                                      for c in d["comparisons"]] == ["NE"] and "NE weft." in words(r))])),
        ("At {} the {} lies on top and the words say {}.",
         (ROW, lambda r: given(cells(r, record(r))["upper"] == "weft", record(r), marks(r)[record(r) + ".through"]["ink"]["name"],
                               *told(r, r"Selected upper thread — (\w+)\.")))),
    ],
    "Which arrow still points to the same spot?": [
        ("The one from the {} to the {}.", (ROW, lambda r: owners(r, "draw"))),
        ("Its tip stays at `{}`.",
         (OPEN, lambda r: marks(r)["draw"]["b"] == {"x": 254, "y": 106}
          and [marks(r)[p]["b"]["y"] for p in ("feed", "pass")] == [72, 116]),
         (ROW, lambda r: given(marks(r)["draw"]["b"] == {"x": 254, "y": 106}
                               and [marks(r)[p]["b"]["y"] for p in ("feed", "pass")] == [96, 140], ends(r, "draw")[1]))),
    ],
    "Where does the rain from the roof go?": [
        ("From the {} into the {}, and from its {} to the {}.",
         (ROW, lambda r: given(ends(r, "gather") == ["roof.gutter", "tank.west"] and owners(r, "water") == ["tank", "bed"]
                               and [owners(r, p) for p in ("roofLabel", "tankLabel", "bedLabel")] == [["roof"], ["tank"], ["bed"]],
                               marks(r)["roofLabel"]["text"].lower(), marks(r)["tankLabel"]["text"].lower(),
                               ends(r, "water")[0].split(".")[1], marks(r)["bedLabel"]["text"].lower()))),
    ],
    "Which Review comes after Pack?": [
        ("Step {}, the mark `{}`.",
         (ROW, lambda r: given(ends(r, "from3") == ["step3.exit", "step4.tip"] and marks(r)["title3"]["text"] == "Pack"
                               and [owners(r, p) for p in ("title3", "number4")] == [["step3"], ["step4"]],
                               marks(r)["number4"]["text"],
                               *(p for p, m in marks(r).items() if m.get("text") == "Review" and owners(r, p) == ["step4"])))),
        ("The other Review is step {}.",
         (ROW, lambda r: given([p for p, m in marks(r).items() if m.get("text") == "Review"] == ["title2", "title4"]
                               and owners(r, "title2") == owners(r, "number2"), marks(r)["number2"]["text"]))),
    ],
    "Can a task have no list?": [
        ("{}.", (ROW, lambda r: given(ends(r, "listCount") == ["list.left"],
                                      yes(marks(r)["listCount"]["text"].startswith("0"))))),
        ("Each task belongs to exactly one list, but a list can have no tasks.",
         (ROW, lambda r: marks(r)["listCount"]["text"] == "1" and marks(r)["taskCount"]["text"] == "0..*"
          and ends(r, "taskCount") == ["task.right"]
          and words(r) == "Each task belongs to exactly one list. A list can have zero or more tasks.")),
    ],
    "Which Held goes back to the caller?": [
        ("The mark `{}`, from {} to {}.",
         (ROW, lambda r: given(ends(r, "call") == ["desk.call", "store.call"] and marks(r)["replyLabel"]["text"] == "reply Held",
                               *(p for p in ("call", "reply", "signal") if owners(r, p) == ["store", "desk"]),
                               *(name.capitalize() for name in owners(r, "reply"))))),
        ("The other one is a {} to {}.",
         (ROW, lambda r: given(marks(r)["signalLabel"]["text"].endswith(" Held") and owners(r, "signal")[0] == "store",
                               marks(r)["signalLabel"]["text"].split()[0], owners(r, "signal")[1].capitalize()))),
    ],
    "Which number follows the water?": [
        ("The label “{}”.", (ROW, lambda r: given(marks(r)["water"]["a"]["y"] == 42, marks(r)["rain"]["text"]))),
        ("The text “{}” does not change.",
         (ROW, lambda r: [marks(r)["marks"]["text"]]), (OPEN, lambda r: marks(r)["marks"]["text"] == "4 marks")),
    ],
    "Where is the slider after a partial turn?": [
        # One unit is 25 wide.
        ("About {} units to the right of the hub.",
         (ROW, lambda r: [num((marks(r)["block.outer"]["a"]["x"] - marks(r)["hub.rim"]["centre"]["x"]) / 25)])),
        ("The rod is still {} units long.",
         (ROW, lambda r: given(marks(r)["arm"]["a"] == marks(r)["pin.rim"]["centre"]
                               and marks(r)["arm"]["b"] == marks(r)["guide.rim"]["centre"], num(length(marks(r)["arm"]) / 25)))),
    ],
    "How far to the right does the lantern swing?": [
        # One metre is 17 wide. The angle is measured from an arm that points up.
        ("{} m, with an arm of {} m at {}°.",
         (ROW, lambda r: given(marks(r)["rod"]["b"] == marks(r)["source.bulb"]["centre"]
                               and marks(r)["rod"]["a"] == marks(r)["pivot"]["centre"]
                               and marks(r)["rod"]["b"]["y"] < marks(r)["rod"]["a"]["y"],
                               num((marks(r)["rod"]["b"]["x"] - marks(r)["rod"]["a"]["x"]) / 17), num(length(marks(r)["rod"]) / 17),
                               num(degrees(asin((marks(r)["rod"]["b"]["x"] - marks(r)["rod"]["a"]["x"]) / length(marks(r)["rod"]))))))),
    ],
    "When do both test suites finish together?": [
        # One minute is 44 wide and the clock starts at 184.
        ("At minute {}, when the browser tests take {} minutes.",
         (ROW, lambda r: given(marks(r)["newWeb"]["b"]["x"] == marks(r)["newData"]["b"]["x"],
                               num((marks(r)["newWeb"]["b"]["x"] - 184) / 44), num(length(marks(r)["newWeb"]) / 44)))),
        ("With {} minutes the pipeline still takes {}.",
         (OPEN, lambda r: given("the pipeline takes 14 min." in words(r), num(length(marks(r)["newWeb"]) / 44),
                                num((marks(r)["newFinish.rule"]["a"]["x"] - 184) / 44)))),
    ],
    "Can the rope just reach across 46 m?": [
        ("{}.", (ROW, lambda r: [CAN[r["classification"]["result"]]])),
        ("Its length is between {} m and {} m.",
         (ROW, lambda r: given("River span 46 m." in words(r), *told(r, r" from (\S+) m to (\S+) m\.")))),
        ("The rope `{}` ends at {} m and cannot.",
         ("--pick view bank --sample span 46",
          lambda r: given(r["classification"]["result"] == "none", record(r), *told(r, r" from \S+ m to (\S+) m\.")))),
    ],
    "Can the sage reach 15 cm?": [
        ("{}.", (ROW, lambda r: [CAN[r["classification"]["result"]]])),
        ("Its height is between {} cm and {} cm.",
         (ROW, lambda r: given("Growth goal 15 cm." in words(r), *told(r, r" from (\S+) cm to (\S+) cm\.")))),
    ],
    "Which kite heights reach the ribbon?": [
        ("Those from {} m to {} m.",
         (ROW, lambda r: given((r["classification"]["result"], r["classification"]["operator"]) == ("some", ">="),
                               *told(r, r" Ribbon at (\S+) m\.$"), cells(r, "park")["high"]))),
        ("At the park the kite flies between {} m and {} m.",
         (ROW, lambda r: given([cells(r, "park")[c] for c in ("low", "high")]
                               == [*told(r, r"lower bound (\S+) m · upper bound (\S+) m\.")],
                               cells(r, "park")["low"], cells(r, "park")["high"]))),
    ],
    "Which limit is missing for the faded dye?": [
        ("The {} one.",
         (ROW, lambda r: given(r["classification"]["result"] == "missing",
                               *(name for name, column in (("lower", "low"), ("upper", "high")) if cells(r, "faded")[column] is None)))),
        ("The upper limit is {} cm.",
         (ROW, lambda r: told(r, r"Lower bound not recorded, upper bound (\S+) cm\."))),
    ],
    "Which place has no count?": [
        ("{} is not recorded.",
         (ROW, lambda r: given("Well not recorded." in words(r),
                               *(place.capitalize() for place, count in cells(r, "today").items() if count is None)))),
        ("Pond has a count, and it is {}.",
         (ROW, lambda r: given(cells(r, "today")["pond"] in told(r, r" Pond (\d+),"), cells(r, "today")["pond"]))),
    ],
    "Can ten trays take all 100 tarts?": [
        ("At {} cm, {}.",
         (OPEN, lambda r: (*told(r, r" and (\S+) cm deep\."),
                           yes(words(r).endswith("Ten trays carry all 100 tarts.") and not seen_part(r, "warning")).lower()))),
        ("At {} cm the top row sticks out by {} cm and only {} fit.",
         (ROW, lambda r: given(seen_part(r, "warning"), *told(
             r, r" and (\S+) cm deep\. The top row sticks out by (\S+) cm\. Ten trays carry only (\d+) tarts\.$")))),
    ],
    "Which arrangement seats fourteen?": [
        ("One row of {} tables.",
         (ROW, lambda r: given(len(table_rows(r, "b")) == 1 and seats(r, "b") == 14 and marks(r)["rightCount"]["text"] == "14 seats",
                               spelled(sum(table_rows(r, "b")))))),
        ("{} rows seat {}.",
         (ROW, lambda r: given(table_rows(r, "a") == [3, 3] and marks(r)["leftCount"]["text"] == f"{seats(r, 'a')} seats",
                               spelled(len(table_rows(r, "a"))).capitalize(), seats(r, "a")))),
    ],
    "Does Omar say how they travelled out?": [
        ("He only denies the ferry.",
         (ROW, lambda r: words(r).startswith("Ferry on the way out?")
          and words(r).endswith("Omar — No ferry on the way out.")
          and not seen_part(r, "crossing") and not seen_part(r, "footpath"))),
        ("For the way `{}` he is not recorded at all.",
         ("--pick leg back --sample speaker 1",
          lambda r: given(words(r).endswith("Omar — not recorded") and cells(r, record(r))["omar"] is None, record(r)))),
    ],
    "Who reports a blue arc at dusk?": [
        ("{}.", (ROW, lambda r: given(seen_part(r, "arch"), *told(r, r"^A blue arc at dusk\? (\w+) — Yes — a blue arc!$")))),
        ("In the record `{}` {} denies it and the sky stays empty.",
         ("--pick plate duskMira",
          lambda r: given(not seen_part(r, "arch") and not seen_part(r, "band"), record(r),
                          *told(r, r"^A blue arc at dusk\? (\w+) — No, I didn't see an arc\.$")))),
    ],
    "What did the observer leave out?": [
        ("The {} and the {}.",
         (ROW, lambda r: given(words(r).count("not recorded") == 2,
                               *(column for column, value in cells(r, "noon").items() if value is None)))),
        ("{} arms and kelp are recorded.",
         (ROW, lambda r: [spelled(count).capitalize() for count in [sum(p.endswith(".point") for p in marks(r))]
                          if words(r).startswith(f"Sea star with {count} arms.") and "Ground — Kelp." in words(r)])),
    ],
    "Did the gate open later at the same level?": [
        ("{}.", (ROW, lambda r: [yes(words(r).endswith("Yes. The level matches and the gate changes from shut to open."))])),
        ("It was {} at {} min and {} at {} min, both at {} m.",
         ("--pick visit wait", lambda r: given(visit(r)[2] == "4", *visit(r)[:2])), (ROW, visit)),
    ],
}
