# Small experiments in Blood

[Read the observations first](evidence.md). These are the tests used to challenge the proposal on Windows. The fixtures deliberately know particular strings and cases. The production reader and writer still have to be designed in full and tested against real documents.

For each experiment use a **separate** throwaway directory outside the project. Save the two named blocks as UTF-8 files there. Run [the queue command](evidence.md#running-blood-on-this-pc) in that directory. The UI experiment needs the package lock step there first. The tests run without opening a window.

## Editing and shared scales

Eight tests. A text prefix stands in for a field in a known fixture. These tests also include a count-only model of drawing limits.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "trial" }
```

`trial_tests.blood`

```blood
namespace trial

// Synthetic numeric state, not a board reader.
priv fn target(base: i64, shown: i64, present: bool, by_value: bool) -> bool {
    if by_value { base != shown } else { present }
}

test "scope decisions and two changes" {
    let bases: [i64; 3] = [4,4,4]
    let shown: [i64; 3] = [4,4,9]
    let present: [bool; 3] = [false,true,true]
    for i in 0..3 {
        let by_owner = target(bases[i], shown[i], present[i], false)
        let by_value = target(bases[i], shown[i], present[i], true)
        assert (by_owner != by_value) == (i == 1)
        assert (by_owner != true) == (i == 0)
    }
    for j in 0..2 {
        let base: i64 = 2
        let scene: i64 = 5
        let actions: [i64; 2] = [2,4]
        for next in actions {
            if target(base, scene, true, j == 0) { scene = next } else { base = next }
            if next == 2 { assert base == 2 && scene == 2 }
        }
        if j == 0 { assert base == 4 && scene == 2 } else { assert base == 2 && scene == 4 }
    }
}

// Only for fixtures with a unique, unambiguous prefix and exact old value.
priv fn patch(s: str, prefix: str, was: str, now: str, stop: str) -> str {
    let token = "$prefix$was$stop"
    if std.text.count(s, prefix) != 1 || std.text.count(s, token) != 1 { return s.clone() }
    std.text.replace(s, token, "$prefix$now$stop")
}

test "counts on latest fixture versus stale rewrite" {
    let start = "Shade: 2\nSun: 7\nLater.Shade: 5\nTotal: 10"
    let press = patch(start, "Later.Shade: ", "5", "2", "\n")
    assert press == "Shade: 2\nSun: 7\nLater.Shade: 2\nTotal: 10"
    let latest = press.replace("Sun: 7","Sun: 8")
    let finish = patch(latest, "Later.Shade: ", "2", "4", "\n")
    assert finish == "Shade: 2\nSun: 8\nLater.Shade: 4\nTotal: 10"
    assert patch(press, "Later.Shade: ", "2", "4", "\n") != finish
}

test "equal override bytes and competing write" {
    let latest = "reed: A\nscenarios: { shower: { reed.label: A } }\nrain: Drizzle"
    assert patch(latest, "shower: { reed.label: ", "A", "B", " }") == "reed: A\nscenarios: { shower: { reed.label: B } }\nrain: Drizzle"
    let gauges = "oak: 4\nshower.oak: 4\nmoss: 8"
    assert patch(gauges, "shower.oak: ", "4", "9", "\n") == "oak: 4\nshower.oak: 9\nmoss: 8"
    let conflict = gauges.replace("shower.oak: 4","shower.oak: 41")
    assert patch(conflict, "shower.oak: ", "4", "9", "\n") == conflict
}

priv fn survey(s: str, depth: i64, separate: bool) -> str {
    let names: str = ""
    for row in s.lines() {
        let cells = row.split(" ")
        if cells.len() == 3 && cells[0].starts_with("shore.plot.row.") {
            let cm = std.text.parse_i64(cells[2]) ?? 999
            let level_y = 180 - depth * (if separate { 6 } else { 3 })
            let point_y = 180 - cm * 3
            if point_y > level_y { names.push(cells[0]) }
        }
    }
    names
}

priv fn offset(s: str, id: str, key: str, value: str, scene: str) -> str {
    if std.text.count(s, "$id.plot.row.reed: ") != 1 || scene != "" { return s.clone() }
    "$s\n$id.$key: $value"
}

test "shared scale control and keyed row edit" {
    let a = "shore.plot.row.reed: 2 24"
    let b = "shore.plot.row.dune: 8 55"
    let normal = "$a\n$b"
    let rev = "$b\n$a"
    let latest = rev.replace("8 55", "8 52")
    assert rev.lines()[0] == b && rev.lines()[0] != a
    let key = "plot.layer.names.reed.offset"
    let edited = offset(latest, "shore", key, "8 -6", "")
    assert edited == "shore.plot.row.dune: 8 52\nshore.plot.row.reed: 2 24\nshore.plot.layer.names.reed.offset: 8 -6"
    let all: [str; 3] = [normal, rev, edited]
    for sample in all {
        let found: i64 = 0
        for row in sample.lines() {
            if row.starts_with("shore.plot.row.reed: ") {
                let cells = row.split(" ")
                found = std.text.parse_i64(cells[2]) ?? 999
            }
        }
        assert found == 24
        assert survey(sample,20,false) == "" && survey(sample,24,false) == ""
        assert survey(sample,40,false) == "shore.plot.row.reed:"
        assert survey(sample,20,true) != "" && survey(sample,40,true) != "shore.plot.row.reed:"
    }
    let missing = "shore.plot.row.dune: 8 52"
    let double = "$a\n$a"
    assert offset(missing, "shore", key, "8 -6", "") == missing
    assert offset(double, "shore", key, "8 -6", "") == double
}

test "two straight vessels six depth pairs" {
    let lhs: [f64; 6] = [0.0,20.0,40.0,0.0,25.0,50.0]
    let rhs: [f64; 6] = [0.0,10.0,20.0,0.0,12.5,25.0]
    for i in 0..6 {
        let v: f64 = if i < 3 { 400.0 } else { 500.0 }
        let p: f64 = (i % 3).to_f64() / 2.0
        assert v * p / 10.0 == lhs[i] && v * p / 20.0 == rhs[i]
        assert (v * p / 10.0 != rhs[i]) == (p > 0.0)
    }
}

// Counts only, no renderer or UI library involved.
priv fn overflow(n: i64, cap: i64, split: bool) -> i64 {
    let used: i64 = 0
    let lost: i64 = 0
    for i in 0..n {
        if used == cap && split { used = 0 }
        if used == cap { lost = lost + 1 } else { used = used + 1 }
    }
    lost
}

test "two independent record limits" {
    assert overflow(256,256,false) == 0 && overflow(128,128,false) == 0
    assert overflow(257,256,false) == 1 && overflow(129,128,false) == 1
    assert overflow(257,256,true) == 0 && overflow(129,128,true) == 0
}

priv fn tip_ok(d: i64, y: i64) -> bool {
    -120 * y == 60 * d && y >= -80 && y < 0
}

priv fn lantern(d: i64) -> (i64,str) {
    let height = d / 2
    (-height, "Height $height")
}

test "one input control eleven states and eleven sign faults" {
    let stale_detected: i64 = 0
    for i in 0..11 {
        let d: i64 = 40 + 10 * i.to_i64()
        let mark = lantern(d)
        assert tip_ok(d, mark.0)
        assert !tip_ok(d, -mark.0)
        let expected: i64 = 20 + 5 * i.to_i64()
        assert mark.1 == "Height $expected"
        if mark.1 != lantern(80).1 { stale_detected = stale_detected + 1 }
    }
    assert stale_detected == 10
}

test "latest input token, changed input cancellation" {
    let press = "d = 80 in 40..140 step 10\nwick = gold"
    let latest = press.replace("gold","blue")
    let saved = patch(latest, "d = ", "80", "120", " in")
    assert saved == "d = 120 in 40..140 step 10\nwick = blue"
    assert saved != patch(press, "d = ", "80", "120", " in")
    let current = latest.replace("80","100")
    assert patch(current, "d = ", "80", "120", " in") == current
    let value = std.text.parse_i64(saved.split(" ")[2]) ?? 0
    let figure = lantern(value)
    assert figure.0 == -60 && figure.1 == "Height 60"
}
```

</details>

## Mechanics, selection and uncertain readings

Seven tests. The arithmetic runs independently of any UI. The narrow caption splice tests rejection against known fixtures.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "trial" }
```

`trial_tests.blood`

```blood
namespace trial

// STANDARD CONTROL. Directly bind marks to one input on a fixed linear scale.
priv fn scale(v: f64, domain: f64, span: f64) -> f64 { span * v / domain }
@derive(Copy)
priv struct Views { priv top: f64, priv dot_y: f64, priv level: f64 }

priv fn render_values(level: f64) -> Views {
    let height = scale(level, 5.0, 100.0)
    Views { top: 100.0 - height, dot_y: 100.0 - scale(level, 5.0, 100.0), level: level }
}

test "ordinary direct binding with a range input moves both views and exposes stale marks" {
    let old = render_values(4.0)
    let drag_y: f64 = 30.0
    let next = render_values(scale(100.0 - drag_y, 100.0, 5.0))
    assert next.level == 3.5
    assert next.top - old.top == 10.0
    assert next.dot_y - old.dot_y == 10.0
    assert old.dot_y != next.top
}

test "one angle drives a rigid crank, the opposite root and endpoint tween fail" {
    let count = 0u64
    for n in 0u64..361u64 {
        let theta = n.to_f64() * std.f64.PI / 180.0
        let x = 3.0 * std.f64.cos(theta)
        let y = 3.0 * std.f64.sin(theta)
        let axial = (25.0 - y*y).sqrt()
        let piston = x + axial
        let dx = piston - x
        assert ((x*x + y*y).sqrt() - 3.0).abs() < 1e-12
        assert ((dx*dx + y*y).sqrt() - 5.0).abs() < 1e-12
        let back = std.f64.atan2(y,x) * 180.0 / std.f64.PI
        let delta = (back - n.to_f64()).abs()
        assert delta < 5e-9 || (delta - 360.0).abs() < 5e-9
        if n == 0 { assert (piston - 8.0).abs() < 1e-12 }
        if n == 90 {
            assert x.abs() < 1e-12 && (y - 3.0).abs() < 1e-12
            assert (piston - 4.0).abs() < 1e-12
            assert x - axial < 0.0
            let blended: f64 = (8.0 + 2.0) / 2.0
            let pin_x: f64 = (3.0 - 3.0) / 2.0
            let pin_y: f64 = (0.0 + 0.0) / 2.0
            assert blended == 5.0 && pin_x == 0.0 && pin_y == 0.0
            assert (blended - piston).abs() > 0.99
        }
        if n == 180 { assert (piston - 2.0).abs() < 1e-12 }
        count += 1
    }
    assert count == 361
}

@derive(Copy, std.Eq)
priv struct Row { priv key: u64, priv minute: u64, priv height: u64, priv gate: u64 }

test "lock table all 96 selections, 72 stale positions, 96 height collisions" {
    let rows = [
        Row { key: 20, minute: 0, height: 1, gate: 1 },
        Row { key: 15, minute: 1, height: 1, gate: 0 },
        Row { key: 31, minute: 4, height: 4, gate: 0 },
        Row { key: 47, minute: 5, height: 4, gate: 2 }
    ]
    let stale = 0u64
    let ties = 0u64
    let correct = 0u64
    for a in 0u64..4u64 {
        for b in 0u64..4u64 {
            if b == a { continue }
            for c in 0u64..4u64 {
                if c == b || c == a { continue }
                let d = 6u64 - a - b - c
                let reordered = [rows[a], rows[b], rows[c], rows[d]]
                for sel in 0u64..4u64 {
                    let target = rows[sel]
                    if reordered[sel] != target { stale += 1 }
                    let same = 0u64
                    let found = 0u64
                    for j in 0u64..4u64 {
                        let r = reordered[j]
                        if r.height == target.height { same += 1 }
                        if r.key == target.key {
                            found += 1
                            assert r == target
                        }
                    }
                    if same > 1 { ties += 1 }
                    if found == 1 { correct += 1 }
                }
            }
        }
    }
    assert stale == 72 && ties == 96 && correct == 96
}

test "one delivered amount bound to the label and two complementary lengths" {
    let total: f64 = 12.0
    let old: f64 = 5.0
    let sent = scale(80.0, 120.0, total)
    assert sent == 8.0
    let before = scale(total - old, total, 120.0)
    let after = scale(total - sent, total, 120.0)
    assert before == 70.0 && after == 40.0
    assert scale(old, total, 120.0) == 50.0
    assert scale(sent, total, 120.0) == 80.0
    assert after + 80.0 == 120.0 && before + 80.0 != 120.0
}

priv fn on_guide(x: f64, y: f64) -> f64 {
    let dx: f64 = 276.0 - 76.0
    let dy: f64 = 148.0 - 148.0
    100.0 * ((x - 76.0) * dx + (y - 148.0) * dy) / (dx*dx + dy*dy)
}

test "rotated guide and off-axis drag recover both sides of the intake" {
    assert on_guide(112.0, 148.0) == 18.0
    assert on_guide(156.0, 145.0) == 40.0
    let bottom: f64 = 112.0
    assert bottom - 18.0 > 82.0 && bottom - 40.0 < 82.0
    assert on_guide(145.0, 156.0) != 40.0
    for i in 0u64..401u64 {
        let height = i.to_f64() / 4.0
        let y = 112.0 - scale(height, 100.0, 100.0)
        assert on_guide(300.0 - 2.0*y, 20.0 + 2.0*64.0) == height
    }
}

test "closed interval versus enumerated truth and incorrect binary midpoint" {
    let all_cases = 0u64
    let mixed = 0u64
    let strict_fault = 0u64
    for a in 0u64..61u64 {
        for b in a..61u64 {
            for h in 0u64..61u64 {
                let reached = 0u64
                let stop = b + 1
                for tide in a..stop {
                    if tide >= h { reached += 1 }
                }
                let oracle = if reached == 0 { 0u64 } else if reached == stop - a { 2u64 } else { 1u64 }
                let rule = if b < h { 0u64 } else if a >= h { 2u64 } else { 1u64 }
                let strict = if b <= h { 0u64 } else if a > h { 2u64 } else { 1u64 }
                assert rule == oracle
                if strict != oracle { strict_fault += 1 }
                if oracle == 1 {
                    let midpoint = if a+b >= 2*h { 2u64 } else { 0u64 }
                    assert midpoint != oracle
                    mixed += 1
                }
                all_cases += 1
            }
        }
    }
    assert all_cases == 115351 && mixed == 37820
    assert strict_fault == 3721
}

// Deliberately small fixture grammar. One top-level run line, three exact fields.
// Anchor the digit from the latest UTF-8 line, keeping comments and CRLF bytes.
priv fn accept_delivery(text: str) -> str {
    let offset = 0u64
    let digit = 0u64
    let owners = 0u64
    for line in text.split("\n") {
        if line.starts_with("run: ") {
            owners += 1
            let fields = line.split("{sent=")
            if fields.len() != 2 { return text.clone() }
            if line.split("{fill=").len() != 2 { return text.clone() }
            if !fields[0].contains("{fill=12mL}") { return text.clone() }
            if !fields[1].starts_with("5mL}") { return text.clone() }
            if !fields[1].contains("{left=fill-sent}") { return text.clone() }
            digit = offset + fields[0].len + 6
        }
        offset += line.len + 1
    }
    if owners != 1 { return text.clone() }
    text[0..digit].concat("8").concat(text[digit + 1..text.len])
}

test "guarded digit splice keeps CRLF and a Unicode decoy and rejects all six conflicts" {
    let row: str = "run: \"From {fill=12mL} of dye, {sent=5mL} went to the press. {left=fill-sent} remains.\"\r\n"
    let fresh = "# café 水\r\n".concat(row.replace("From", "β at 5mL. From"))
    let expected = fresh.replace("sent=5", "sent=8")
    assert accept_delivery(fresh) == expected
    assert fresh.replace("5mL", "8mL") != expected
    let conflicts = [
        fresh.replace("sent=5", "sent=9"),
        fresh.replace("sent=5mL", "sent=5L"),
        fresh.replace("run:", "other:"),
        fresh.concat(row),
        fresh.replace("{sent=5mL}", "{sent=5mL}{sent=5mL}"),
        fresh.replace("fill=12", "fill=15")
    ]
    for s in conflicts { assert accept_delivery(s) == s }
}
```

</details>

## Drawing limits in Blood UI

Three tests with the actual 0.0.21 canvas type. These inspect records retained before presentation. Lock dependencies before testing.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package {
    name: "probe"
    caps: []
    deps: [Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }]
}
```

`probe_tests.blood`

```blood
namespace probe

fn capture(strokes: u64, faces: u64) -> (u64, u64) {
    let c = ui.canvas.Ctx.new(ui.Rect.new(0.0, 0.0, 640.0, 640.0), 0u64)
    let ink = ui.Color.srgb(24u8, 64u8, 90u8, 1.0)
    let st = ui.canvas.StrokeStyle.plain(ink)
    for i in 0..strokes {
        let y = i.to_f32() * 2.0 + 4.0
        c.line(ui.canvas.Pt.new(5.0, y), ui.canvas.Pt.new(90.0, y), st)
    }
    for k in 0..faces {
        let y = k.to_f32() * 4.0 + 4.0
        c.tri_solid(ui.canvas.Pt.new(96.0, y), ui.canvas.Pt.new(130.0, y), ui.canvas.Pt.new(96.0, y + 3.0), ink, 0u32)
    }
    (c.len(), c.tri_len())
}

test "an ordinary small motif fits" { assert capture(24, 12) == (24u64, 12u64) }
test "one canvas reaches a limit on both kinds" { assert capture(257, 129) == (256u64, 128u64) }
test "two fresh contexts can hold those record counts" {
    let (a, b) = capture(256, 128)
    let (x, y) = capture(1, 1)
    assert (a + x, b + y) == (257u64, 129u64)
}
```

</details>

## Selecting, checking a sentence and guarding an edit

Three Blood tests after the first council round. The row test uses four to five integer codes in most cases and three after removal. The second test checks the defined level and upper-gate predicate. The byte test is a deliberately narrow assignment format with an explicit mapping change flag. It is independent of a host, full grammar and disk.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "choices" }
```

`choices_tests.blood`

```blood
namespace choices

// Experiment A. Rows are already in display order. An absent or ambiguous
// "wait" should clear selection. 0=clear, 1=enter, 2=shut, 3=wait, 4=go.
priv fn recover(keys: Vec<u64>, times: Vec<u64>, rule: u64) -> u64 {
    if rule == 0 { return keys[2] }
    let hits = 0u64
    let found = 0u64
    for i in 0..keys.len() {
        if (rule == 1 && times[i] == 4) || (rule == 2 && keys[i] == 3) {
            hits += 1
            found = keys[i]
        }
    }
    if hits == 1 { found } else { 0u64 }
}

test "retain selection through actual changes in membership and time" {
    let ids: Vec<Vec<u64>> = [
        [1,2,3,4], [1,2,5,3,4], [1,3,4], [1,2,3,4],
        [1,2,4], [1,2,5,4], [1,2,5,3,4], [1,2,3,3,4]
    ]
    let times: Vec<Vec<u64>> = [
        [0,1,4,5], [0,1,3,4,5], [0,4,5], [0,1,3,5],
        [0,1,5], [0,1,4,5], [0,1,4,5,6], [0,1,4,5,6]
    ]
    let want: Vec<u64> = [3,3,3,3,0,0,3,0]
    let wrong: Vec<u64> = [0,0,0]
    let lost: Vec<u64> = [0,0,0]
    for i in 0..want.len() {
        for method in 0..3u64 {
            let got = recover(ids[i], times[i], method)
            if got != want[i] {
                if got == 0 { lost[method] += 1 } else { wrong[method] += 1 }
            }
        }
    }
    assert wrong == [6u64, 3u64, 0u64]
    assert lost == [0u64, 1u64, 0u64]
}

// Experiment B. Equal levels, upper gate initially shut, then open.
// The reference checks the two discrete observations, not all times in between.
test "a sentence can go stale even when all displayed numbers update" {
    let cases = 0u64
    let valid = 0u64
    let false_static = 0u64
    let false_level = 0u64
    let full_mismatch = 0u64
    for x in 0..6u64 {
        for y in 0..6u64 {
            for before in 0..2u64 {
                for after in 0..2u64 {
                    let expected = match (before, after) { (0, 1) => x == y, _ => false }
                    let both = x == y && before == 0 && after == 1
                    if expected { valid += 1 } else {
                        false_static += 1
                        if x == y { false_level += 1 }
                    }
                    if both != expected { full_mismatch += 1 }
                    cases += 1
                }
            }
        }
    }
    assert cases == 144 && valid == 6
    assert false_static == 138 && false_level == 18 && full_mismatch == 0
}

// Experiment C. Minimal assignment fixtures only. No quotes or nested syntax.
// Find one unique named literal in the latest bytes. Preserve comments and CRLF.
priv fn span(source: str, name: str, expected: str) -> Option<u64> {
    let pos = 0u64
    let seen = 0u64
    let at = 0u64
    for row in source.split("\n") {
        let body = row.split("#")[0]
        let fields = body.split("=")
        if fields[0].trim() == name {
            if fields.len() != 2 || fields[1].trim() != expected { return .None }
            seen += 1
            at = pos + fields[0].len + 1 + (fields[1].len - fields[1].trim_start().len)
        }
        pos += row.len + 1
    }
    if seen == 1 { .Some(at) } else { .None }
}

priv const PRESS: str = "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m"

priv fn attempt(source: str, rule: u64, transform_same: bool) -> Option<str> {
    let .Some(at) = span(source, "wait.level", "4 m") else { return .None }
    if rule == 0 && (source != PRESS || !transform_same) { return .None }
    if rule == 2 {
        if !transform_same { return .None }
        if span(source, "cap", "5 m") is .None || span(source, "axis", "level") is .None { return .None }
    }
    let changed = source[0..at].concat("3.5").concat(source[at+1..source.len])
    if span(changed, "wait.level", "3.5 m") is .None { return .None }
    .Some(changed)
}

test "field plus dependency guards on a known narrow source format" {
    let good = [
        PRESS.clone(),
        PRESS.replace("go.level = 4", "go.level = 2"),
        PRESS.replace("base.level = 4", "base.level = 3"),
        PRESS.replace("\n", "\r\n"),
        PRESS.replace("wait.level = 4 m", "  wait.level = 4 m  # café 水"),
        PRESS.replace("wait.level = 4 m\ncap = 5 m", "cap = 5 m\nwait.level = 4 m"),
        "# wait.level = 4 m\n".concat(PRESS),
        PRESS.concat("\nextra = 55")
    ]
    let bad = [
        PRESS.replace("wait.level = 4 m", "wait.level = 3 m"),
        PRESS.replace("wait.level = 4 m", "wait.level = 4 cm"),
        PRESS.replace("wait.level", "gone.level"),
        PRESS.concat("\nwait.level = 4 m"),
        PRESS.replace("cap = 5 m", "cap = 8 m"),
        PRESS.replace("axis = level", "axis = depth"),
        PRESS.concat("\ncap = 5 m"),
        PRESS.clone()
    ]
    let blocked: Vec<u64> = [0,0,0]
    let unsafe: Vec<u64> = [0,0,0]
    for rule in 0..3u64 {
        for i in 0..good.len() {
            let text = good[i]
            let updated = attempt(text, rule, true)
            if updated is .Some(out) {
                let expected = if i == 6 {
                    "# wait.level = 4 m\n".concat(PRESS.replace("wait.level = 4 m", "wait.level = 3.5 m"))
                } else { text.replace("wait.level = 4 m", "wait.level = 3.5 m") }
                assert out == expected
            } else { blocked[rule] += 1 }
        }
        for i in 0..bad.len() {
            if attempt(bad[i], rule, i != 7) is .Some(_) { unsafe[rule] += 1 }
        }
    }
    assert blocked == [7u64,0u64,0u64]
    assert unsafe == [0u64,4u64,0u64]
}
```

</details>

## Which overlapping mark wins

Native Windows UI probe. Use the package lock step and the build and render commands in [the result](evidence.md#drawing-order-on-windows). To repeat the shared-edge control change the last argument of both calls with vertices 	l, tr, br to ui.engine.TRI_SHARP_CA and both with 	l, br, bl to ui.engine.TRI_SHARP_AB. Keep other triangles and strokes unchanged.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package {
    name: "layers"
    entry: "layers.main"
    caps: []
    deps: [Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }]
}
```

`layers.blood`

```blood
namespace layers

@derive(Copy, Eq) enum Msg { Nothing }
@derive(Copy) struct State { idle: bool = true }

fn paint(mut c: ui.canvas.Ctx) {
    let coral = ui.Color.srgb(243u8, 94u8, 71u8, 1.0)
    let blue = ui.Color.srgb(40u8, 158u8, 224u8, 1.0)
    let pen = ui.canvas.StrokeStyle { width: 20.0, ink: coral }
    for i in 0..4u64 {
        let x: f32 = 50.0 + i.to_f32() * 100.0
        let a = ui.canvas.Pt.new(x - 40.0, 80.0)
        let b = ui.canvas.Pt.new(x, 10.0)
        let d = ui.canvas.Pt.new(x + 40.0, 80.0)
        let l = ui.canvas.Pt.new(x - 43.0, 52.0)
        let r = ui.canvas.Pt.new(x + 43.0, 52.0)
        let tl = ui.canvas.Pt.new(x - 43.0, 42.0)
        let bl = ui.canvas.Pt.new(x - 43.0, 62.0)
        let tr = ui.canvas.Pt.new(x + 43.0, 42.0)
        let br = ui.canvas.Pt.new(x + 43.0, 62.0)
        if i == 0 { c.line(l, r, pen) }
        if i == 2 {
            c.tri_solid(tl, tr, br, coral, 0u32)
            c.tri_solid(tl, br, bl, coral, 0u32)
        }
        c.tri_solid(a, b, d, blue, 0u32)
        if i == 1 { c.line(l, r, pen) }
        if i == 3 {
            c.tri_solid(tl, tr, br, coral, 0u32)
            c.tri_solid(tl, br, bl, coral, 0u32)
        }
    }
}

fn pair(mut c: ui.canvas.Ctx, upper: bool) {
    let blue = ui.Color.srgb(40u8, 158u8, 224u8, 1.0)
    let pen = ui.canvas.StrokeStyle { width: 20.0, ink: ui.Color.srgb(243u8, 94u8, 71u8, 1.0) }
    let x: f32 = if upper { 550.0 } else { 450.0 }
    let y: f32 = if upper { 450.0 } else { 550.0 }
    c.line(ui.canvas.Pt.new(x - 43.0, 52.0), ui.canvas.Pt.new(x + 43.0, 52.0), pen)
    c.tri_solid(ui.canvas.Pt.new(y - 40.0, 80.0), ui.canvas.Pt.new(y, 10.0), ui.canvas.Pt.new(y + 40.0, 80.0), blue, 0u32)
}

fn draw(s: State, mut v: ui.View<Msg>) {
    v.stack("root", ui.Box {}, |mut v| {
        v.canvas("layer", ui.Size { w: 600.0, h: 100.0 }, |mut c, _| { paint(mut c) })
        v.canvas("back", ui.Size { w: 600.0, h: 100.0 }, |mut c, _| { pair(mut c, false) })
        v.canvas("front", ui.Size { w: 600.0, h: 100.0 }, |mut c, _| { pair(mut c, true) })
    })
}

fn on(mut s: State, move msg: Msg, move cmds: ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    s.idle = true
    move cmds
}

pub fn main() -> u8 {
    provide { ui.WindowHost } { ui.run("Layers", 600.0, 100.0, State {}, draw, on) }
}
```

</details>

## Four additional challenges

Make a separate copy of the preceding [three-choice experiment](#selecting-checking-a-sentence-and-guarding-an-edit) with the same package. Add these two lines to its third test at the indicated points. Append the four tests and helpers below, then rerun.

<details>
<summary>Show the two insertions and extra Blood source</summary>

Immediately after `let updated = attempt(text, rule, true)` inside the good-case loop add

```blood
if rule == 2 { assert updated == mutant(text, true) }
```

Immediately after the `unsafe[rule]` increment line inside the bad-case loop add

```blood
if rule == 2 { assert mutant(bad[i], i != 7) is .None }
```

At the end of the file add

```blood
// Append these tests to choices_tests.blood in a separate trial copy.

test "a fresh pair needs a fresh sentence after either acceptance order" {
    let histories = 0u64
    let stale_true = [0u64, 0u64]
    let stale_false = [0u64, 0u64]
    for a in 0..6u64 {
        for b in 0..6u64 {
            for x in 0..6u64 {
                for y in 0..6u64 {
                    if a != x && b != y {
                        let old = [a == y, x == b]
                        let latest = x == y
                        for order in 0..2u64 {
                            if old[order] && !latest { stale_true[order] += 1 }
                            if !old[order] && latest { stale_false[order] += 1 }
                        }
                        histories += 1
                    }
                }
            }
        }
    }
    assert histories == 900
    assert stale_true == [150u64, 150u64]
    assert stale_false == [150u64, 150u64]
}

// Plant a fault that skips the transform check only when the bytes changed.
priv fn mutant(source: str, same: bool) -> Option<str> {
    attempt(source, 2, same || source != PRESS)
}

test "a changed mapping matters after an unrelated edit too" {
    let other = PRESS.replace("go.level = 4", "go.level = 2")
    assert mutant(PRESS, false) is .None
    assert mutant(other, true) is .Some(_)
    assert attempt(other, 2, true) is .Some(_)
    assert mutant(other, false) is .Some(_)
    assert attempt(other, 2, false) is .None
    assert attempt(PRESS, 2, false) is .None
}

priv fn omit(index: u64, a: bool, b: bool, c: bool) -> bool {
    match index {
        0 => b && c, 1 => a && c, 2 => a && b,
        3 => a, 4 => b, 5 => c, _ => true
    }
}

test "change each premise and return to the first pair" {
    let facts = [(true, true, true), (false, true, true),
                 (true, false, true), (true, true, false)]
    let seq = [0u64,1,0,2,0,3,0]
    let failures = [0u64,0,0,0,0,0,0]
    let cached = false
    let last_equal = false
    let stale = 0u64
    for k in seq {
        let (e, s, o) = facts[k]
        let want = k == 0
        if e != last_equal { cached = e && s && o }
        if cached != want { stale += 1 }
        last_equal = e
        for i in 0..7u64 {
            if omit(i,e,s,o) != want { failures[i] += 1 }
        }
    }
    assert failures == [1u64,1,1,2,2,2,3]
    assert stale == 2
}

test "a selected key can be present while its point is not independently visible" {
    let samples = [(4u64,236u64,1u64,false),(5u64,290u64,2u64,false),(6u64,0u64,0u64,true)]
    let wrong = [0u64,0,0]
    for (minute, expected, count, outside) in samples {
        let x = 20 + 54 * minute
        let hidden = x - 6 > 310
        let silent = (if hidden {0u64} else {x}, if hidden {0u64} else {1u64}, false)
        let clamped = (if x > 290 {290u64} else {x}, 1u64, false)
        let report = if minute > 5 { (0u64,0u64,true) } else {
            (x, if x == 290 {2u64} else {1u64}, false)
        }
        let all = [silent, clamped, report]
        for i in 0..3u64 {
            if all[i] != (expected,count,outside) { wrong[i] += 1 }
        }
    }
    assert wrong == [2u64,2,0]
}
```

</details>
