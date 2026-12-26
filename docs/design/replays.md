# Independent test sources

[Read the results and their limits](checks.md) · [Main experiments](experiments.md)

Two testers independently prepared Blood trials from the claims without seeing the contributors' proofs. The first also replayed two shared tests as controls. The lead used a fresh directory per set with only the two files below, and ran [the queued `blood test` command](evidence.md#running-blood-on-this-pc) on Windows. Save code as UTF-8 with LF. These synthetic files assume the exact fixtures shown. They do not include a product parser, editor or renderer.

## Established approaches

Nine tests including two replays of B and C. All nine were executed in a clean copy and passed.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "trial" }
```

`trial_tests.blood`

```blood
namespace trial

// Levels are in half metres. A named endpoint is a tuple of (reading, open).
priv fn claim(w: i64, g: i64, wait_open: bool, go_open: bool) -> bool {
    w == g && !wait_open && go_open
}

priv fn render(w: i64, g: i64, wait_open: bool, go_open: bool) -> str {
    let verdict = if claim(w,g,wait_open,go_open) { "yes" } else { "raw" }
    let first = if wait_open { "open" } else { "shut" }
    let last = if go_open { "open" } else { "shut" }
    "wait $w $first go $g $last $verdict"
}

test "named pair at fixed gate settings through reversal, time and level edits" {
    let count = 0u64
    for w in 0..4u64 {
        for g in 0..4u64 {
            if w == g { continue }
            for e in 0..4u64 {
                if w == e || g == e { continue }
                let s = 6u64 - w - g - e
                for wt in [4i64,6i64] {
                    for value in [7i64,8i64] {
                        let names: [i64; 4] = [0,0,0,0]
                        names[w] = 3
                        names[g] = 4
                        names[e] = 1
                        names[s] = 2
                        let times: [i64; 4] = [0,0,0,0]
                        let levels: [i64; 4] = [2,2,2,2]
                        let gate = [false,false,false,false]
                        times[w] = wt
                        times[g] = 5
                        times[s] = 1
                        levels[w] = value
                        levels[g] = 8
                        gate[g] = true
                        let a = 0u64
                        let b = 0u64
                        for i in 0..4u64 {
                            if names[i] == 3 { a = i }
                            if names[i] == 4 { b = i }
                        }
                        assert times[a] == wt && times[b] == 5 && levels[a] == value && levels[b] == 8
                        assert claim(levels[a],levels[b],gate[a],gate[b]) == (levels[a] == levels[b])
                        count += 1
                    }
                }
            }
        }
    }
    assert count == 96
    for go_open in [true,false,true] {
        let display = render(8,8,false,go_open)
        if go_open { assert display == "wait 8 shut go 8 open yes" }
        else { assert display == "wait 8 shut go 8 shut raw" }
        assert claim(8,8,false,go_open) == go_open
    }
}

test "all 144 gate states against a sparse oracle" {
    // Base-12 observation pair. In each observation the low bit denotes open.
    let yes: Vec<i64> = [1,27,53,79,105,131]
    let mismatch = 0u64
    let false_yes = 0u64
    let false_no = 0u64
    let stale = 0u64
    let first_fault = 0u64
    let last_fault = 0u64
    for n in 0i64..144i64 {
        let first = n / 12
        let last = n % 12
        let w = first / 2
        let g = last / 2
        let wp = first % 2 == 1
        let gp = last % 2 == 1
        let expected = yes.contains(n)
        let actual = claim(2*w,2*g,wp,gp)
        let equal = w == g
        if actual != expected { mismatch += 1 }
        if !expected { stale += 1 }
        if equal && !expected { false_yes += 1 }
        if !equal && expected { false_no += 1 }
        if (equal && gp) != expected { first_fault += 1 }
        if (equal && !wp) != expected { last_fault += 1 }
    }
    assert mismatch == 0 && stale == 138
    assert false_yes == 18 && false_no == 0
    assert first_fault == 6 && last_fault == 6
}

test "four single condition cases and both omissions" {
    // Three conditions encoded as bits. 7 yes, 3 level changed, 5 wait changed, 6 go changed.
    let cases = [7i64,3i64,5i64,6i64]
    let miss_w = 0u64
    let miss_g = 0u64
    for bits in cases {
        let equal = (bits & 4) != 0
        let wp = (bits & 2) == 0
        let gp = (bits & 1) != 0
        let yes = bits == 7
        let w = if equal { 8i64 } else { 7i64 }
        assert claim(w,8,wp,gp) == yes
        if !yes {
            let mask = 7i64 ^ bits
            assert (mask & (mask - 1)) == 0
        }
        if (equal && gp) != yes { miss_w += 1 }
        if (equal && !wp) != yes { miss_g += 1 }
        if bits == 3 { assert miss_w == 0 && miss_g == 0 }
    }
    assert miss_w == 1 && miss_g == 1
    let two = 7i64 ^ 4i64
    assert (two & (two - 1)) != 0 && !claim(8,8,true,false)
}

priv fn retry(w: i64, g: i64, new_w: i64, new_g: i64, first_wait: bool) -> (bool,bool,bool) {
    let preview_w = if first_wait { w } else { new_w }
    let preview_g = if first_wait { new_g } else { g }
    let rev: i64 = 0
    let press = rev
    let x = w
    let y = g
    if first_wait { x = new_w } else { y = new_g }
    rev += 1
    let refused = press != rev
    assert refused
    let retry_rev = rev
    if retry_rev == rev {
        if first_wait { y = new_g } else { x = new_w }
        rev += 1
    }
    assert x == new_w && y == new_g && rev == 2
    let done = render(x,y,false,true)
    let expected = if new_w == new_g { "yes" } else { "raw" }
    assert done == "wait $new_w shut go $new_g open $expected"
    let overwritten = preview_w != x || preview_g != y
    (claim(preview_w,preview_g,false,true), claim(x,y,false,true), overwritten)
}

test "two authors stale preview in both orders plus strict revision retry" {
    for first in [true,false] {
        let both = 0u64
        let wrong_yes = 0u64
        let wrong_no = 0u64
        let loss = 0u64
        for w in 0i64..6i64 {
            for g in 0i64..6i64 {
                for a in 0i64..6i64 {
                    for b in 0i64..6i64 {
                        if a == w || b == g { continue }
                        let r = retry(2*w,2*g,2*a,2*b,first)
                        both += 1
                        if r.0 && !r.1 { wrong_yes += 1 }
                        if !r.0 && r.1 { wrong_no += 1 }
                        if r.2 { loss += 1 }
                    }
                }
            }
        }
        assert both == 900 && wrong_yes == 150 && wrong_no == 150 && loss == 900
    }
    let stale_yes = retry(4,8,6,4,true)
    let stale_no = retry(4,8,6,6,true)
    assert stale_yes.0 && !stale_yes.1 && !stale_no.0 && stale_no.1
}

// The input strings are the shared assignment fixtures. The implementation
// works line by line and never borrows any code from the fixture's editor.
priv const START: str = "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m"

priv fn single(source: str, key: str, value: str) -> bool {
    let matches = 0u64
    for row in source.lines() {
        let parts = row.split("#")[0].split("=")
        if parts[0].trim() == key {
            if parts.len() != 2 || parts[1].trim() != value { return false }
            matches += 1
        }
    }
    matches == 1
}

priv fn permitted(changed: bool, same: bool, fault: bool) -> bool {
    if fault { same || changed } else { same }
}

priv fn update(source: str, same: bool, fault: bool) -> str {
    if !single(source,"axis","level") || !single(source,"cap","5 m") || !single(source,"wait.level","4 m") { return "" }
    if !permitted(source != START, same, fault) { return "" }
    let rows = source.split("\n")
    for i in 0..rows.len() {
        if rows[i].trim_start().starts_with("wait.level = ") {
            rows[i] = rows[i].replace("4 m", "3.5 m")
        }
    }
    let saved = std.text.join(rows,"\n")
    if single(saved,"wait.level","3.5 m") { saved } else { "" }
}

test "sixteen fixture outcomes plus one combined change" {
    let good = [
        START.clone(),
        START.replace("go.level = 4", "go.level = 2"),
        START.replace("base.level = 4", "base.level = 3"),
        START.replace("\n", "\r\n"),
        START.replace("wait.level = 4 m", "  wait.level = 4 m  # café 水"),
        START.replace("wait.level = 4 m\ncap = 5 m", "cap = 5 m\nwait.level = 4 m"),
        "# wait.level = 4 m\n".concat(START),
        START.concat("\nextra = 55")
    ]
    let bad = [
        START.replace("wait.level = 4 m","wait.level = 3 m"),
        START.replace("wait.level = 4 m","wait.level = 4 cm"),
        START.replace("wait.level","gone.level"),
        START.concat("\nwait.level = 4 m"),
        START.replace("cap = 5 m","cap = 8 m"),
        START.replace("axis = level","axis = depth"),
        START.concat("\ncap = 5 m"),
        START.clone()
    ]
    for i in 0..8u64 {
        let a = update(good[i],true,false)
        let b = update(good[i],true,true)
        assert a == b && a != ""
        assert a.replace("wait.level = 3.5 m","wait.level = 4 m") == good[i]
        assert update(bad[i],i != 7,false) == "" && update(bad[i],i != 7,true) == ""
    }
    assert update(good[1],false,false) == ""
    assert update(good[1],false,true) == "base.level = 4 m\nwait.level = 3.5 m\ncap = 5 m\naxis = level\ngo.level = 2 m"
    assert update(bad[4],false,true) == "" && update(bad[4],false,false) == ""
}

test "two by two transform guards and inverse guide" {
    let wrong = 0u64
    for changed in [false,true] {
        for same in [false,true] {
            let d = permitted(changed,same,false) != permitted(changed,same,true)
            assert d == (changed && !same)
            if d { wrong += 1 }
        }
    }
    assert wrong == 1
    // Vertical axis down, 20 points per metre. Offset zero at y=112.
    let release_y: f64 = 42.0
    assert (112.0 - release_y) / 20.0 == 3.5
    assert (132.0 - release_y) / 20.0 == 4.5
    assert (92.0 - release_y) / 20.0 == 2.5
}

// Appended checks use the previous round's common synthetic fixture B and C.
// The reference and data table below are retained verbatim for a direct comparison.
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


// Only changed code inside omitted() is the transformation condition.
priv fn omitted(source: str, rule: u64, transform_same: bool) -> Option<str> {
    let .Some(at) = span(source, "wait.level", "4 m") else { return .None }
    if rule == 0 && (source != PRESS || !transform_same) { return .None }
    if rule == 2 {
        if source == PRESS && !transform_same { return .None }
        if span(source, "cap", "5 m") is .None || span(source, "axis", "level") is .None { return .None }
    }
    let changed = source[0..at].concat("3.5").concat(source[at+1..source.len])
    if span(changed, "wait.level", "3.5 m") is .None { return .None }
    .Some(changed)
}

test "compare exact observed guard and mutant on all common inputs" {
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
    let changed = 0u64
    for i in 0..good.len() {
        let baseline = attempt(good[i], 2, true)
        let mutant = omitted(good[i], 2, true)
        if baseline is .Some(x) {
            if mutant is .Some(y) {
                assert x == y && x == update(good[i],true,true)
            } else { changed += 1 }
        } else { changed += 1 }
    }
    for i in 0..bad.len() {
        if attempt(bad[i], 2, i != 7) is .Some(_) { changed += 1 }
        if omitted(bad[i], 2, i != 7) is .Some(_) { changed += 1 }
    }
    assert changed == 0
    assert attempt(good[1],2,false) is .None
    if omitted(good[1],2,false) is .Some(saved) {
        assert saved == update(good[1],false,true)
        changed += 1
    }
    assert changed == 1
    assert attempt(bad[4],2,false) is .None && omitted(bad[4],2,false) is .None
}
```

</details>

## New combinations

Five independent tests. All five were executed in a clean copy and passed.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "trial" }
```

`trial_tests.blood`

```blood
namespace trial

// One conventional binding. Levels use half-metres, allowing both proposed edits.
priv fn premises(a: u64, b: u64, open_a: bool, open_b: bool) -> u64 {
    let flags = 0u64
    if a == b { flags += 1 }
    if !open_a { flags += 2 }
    if open_b { flags += 4 }
    flags
}

priv fn caption(flags: u64) -> bool { flags == 7 }

test "standard direct binding over all 144 complete pairs and the seven-step display trace" {
    // IDs encode (integer levels x,y, first upper state, second upper state).
    // Exhaustive list of true IDs for shut then open and matching integer values.
    let truth: Vec<u64> = [1,29,57,85,113,141]
    let reached = 0u64
    let wrong = 0u64
    let level_only = 0u64
    let frozen = 0u64
    let illustrations = 0u64
    for id in 0u64..144u64 {
        let x = id / 24
        let y = (id / 4) % 6
        let before = (id / 2) % 2 == 1
        let after = id % 2 == 1
        let mask = premises(2*x, 2*y, before, after)
        let expected = truth.contains(id)
        reached = reached | (1u64 << mask)
        if caption(mask) != expected { wrong += 1 }
        if x == y && !expected { level_only += 1 }
        if !expected { frozen += 1 }
        if (x == 4 && y == 4 && (!before || after)) || (x == 3 && y == 4 && !before && after) { illustrations += 1 }
    }
    assert reached == 255 && illustrations == 4
    assert wrong == 0 && level_only == 18 && frozen == 138
    let trace = [
        premises(8,8,false,true), premises(6,8,false,true), premises(8,8,false,true),
        premises(8,8,true,true), premises(8,8,false,true), premises(8,8,false,false),
        premises(8,8,false,true)
    ]
    let expected: Vec<bool> = [true,false,true,false,true,false,true]
    let cached = true
    let stale = 0u64
    let by_height = 0u64
    for i in 0u64..7u64 {
        assert caption(trace[i]) == expected[i]
        if cached != expected[i] { stale += 1 }
        if ((trace[i] & 1u64) != 0) != expected[i] { by_height += 1 }
        cached = caption(trace[i])
    }
    assert stale == 6 && by_height == 2
}

// Fault IDs 0..6 retain a proper subset of checks. IDs 7..12 force exactly one input.
priv fn disagrees(input: u64, fault: u64) -> bool {
    if fault < 7 { return ((input & fault) == fault) != caption(input) }
    let bit = 1u64 << ((fault - 7) / 2)
    let forced = if fault % 2 == 0 { input | bit } else { input & (7u64 - bit) }
    caption(forced) != caption(input)
}

priv fn detects(suite: u64, start: u64, stop: u64) -> u64 {
    let detected = 0u64
    for fault in start..stop {
        let caught = false
        for input in 0u64..8u64 {
            if (suite & (1u64 << input)) != 0 && disagrees(input, fault) { caught = true }
        }
        if caught { detected += 1 }
    }
    detected
}

test "all 256 suites, seven omissions, six single forced inputs and the minimal four" {
    let a = premises(8,8,false,true)
    let b = premises(6,8,false,true)
    let c = premises(8,8,true,true)
    let d = premises(8,8,false,false)
    assert premises(7,8,false,true) == b
    let pair = (1u64 << a) | (1u64 << b)
    let four = pair | (1u64 << c) | (1u64 << d)
    assert detects(pair,0,7) == 4 && detects(four,0,7) == 7
    assert detects(pair,7,13) == 4 && detects(four,7,13) == 6
    assert detects(255,0,7) == 7 && detects(255,7,13) == 6
    let minima = 0u64
    let minimal_forced = 0u64
    for suite in 0u64..256u64 {
        let size = 0u64
        for i in 0u64..8u64 {
            if (suite & (1u64 << i)) != 0 { size += 1 }
        }
        let positive = (suite & (1u64 << 7u64)) != 0
        let omissions = detects(suite,3,4) + detects(suite,5,7)
        if positive && omissions == 3 {
            assert size >= 4
            if size == 4 { minima += 1 }
        }
        if detects(suite,7,13) == 6 {
            assert size >= 4
            if size == 4 { minimal_forced += 1 }
        }
    }
    assert minima == 1 && minimal_forced == 1
    for fault in [3u64,5u64,6u64,1u64] {
        let count = 0u64
        for flags in [a,b,c,d] {
            if disagrees(flags,fault) { count += 1 }
        }
        assert count == (if fault == 1 { 2u64 } else { 1u64 })
    }
}

test "varying both levels while the gates stay shut then open hides both gate omissions" {
    for x in 0u64..11u64 {
        for y in 0u64..11u64 {
            let f = premises(x,y,false,true)
            assert !disagrees(f,3) && !disagrees(f,5) && !disagrees(f,1)
        }
    }
    assert disagrees(premises(8,8,true,true),5)
    assert disagrees(premises(8,8,false,false),3)
}

@derive(Copy)
priv struct Visit { priv ok: bool, priv at: u64, priv rows: u64 }

priv fn rejected_scan(n: u64) -> Visit { Visit { ok: false, at: 0, rows: n } }

// Masks 1, 2, 4 enable the target, capacity and axis checks independently.
priv fn inspect_text(text: str, wanted: u64, target: str, early: bool) -> Visit {
    let complete = 0u64
    let line_start = 0u64
    let offset = 0u64
    let visits = 0u64
    for line in text.split("\n") {
        visits += 1
        let pieces = line.split("#")[0].split("=")
        let k = pieces[0].trim()
        let bit = if k == "wait.level" { 1u64 } else if k == "cap" { 2u64 } else if k == "axis" { 4u64 } else { 0u64 }
        if (wanted & bit) != 0 {
            if pieces.len() != 2 { return rejected_scan(visits) }
            let v = pieces[1].trim()
            if (bit == 1 && v != target) || (bit == 2 && v != "5 m") || (bit == 4 && v != "level") { return rejected_scan(visits) }
            if (complete & bit) != 0 { return rejected_scan(visits) }
            complete = complete | bit
            if bit == 1 {
                let value_start = pieces[1].len - pieces[1].trim_start().len
                offset = line_start + pieces[0].len + 1 + value_start
            }
            if early && complete == wanted { return Visit { ok: true, at: offset, rows: visits } }
        }
        line_start += line.len + 1
    }
    Visit { ok: complete == wanted, at: offset, rows: visits }
}

@derive(Copy)
priv struct Decision { priv ok: bool, priv rows: u64, priv digit: u64 }

// 0 target alone, 1 separate, 2 together, 3 transform first, 4 planted early success.
priv fn check_edit(text: str, same: bool, mode: u64, expected: str) -> Decision {
    if mode == 3 && !same { return Decision { ok: false, rows: 0, digit: 0 } }
    let initial = inspect_text(text, if mode <= 1 { 1u64 } else { 7u64 }, "4 m", mode == 4)
    let visits = initial.rows
    let ok = initial.ok && (mode == 0 || same)
    if mode == 1 && ok {
        for m in [2u64,4u64] {
            if ok {
                let dependency = inspect_text(text,m,"4 m",false)
                ok = dependency.ok
                visits += dependency.rows
            }
        }
    }
    if ok {
        let pos = initial.at
        let changed = text[0..pos].concat("3.5").concat(text[pos+1..text.len])
        let verify = inspect_text(changed,1,"3.5 m",false)
        visits += verify.rows
        ok = verify.ok
        if ok && expected != "" { assert changed == expected }
    }
    Decision { ok: ok, rows: visits, digit: initial.at }
}

test "three field checks, full postcheck and counterexamples to stopping after three hits" {
    let good: Vec<str> = [
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 2 m",
        "base.level = 3 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\r\nwait.level = 4 m\r\ncap = 5 m\r\naxis = level\r\ngo.level = 4 m",
        "base.level = 4 m\n  wait.level = 4 m  # café 水\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\ncap = 5 m\nwait.level = 4 m\naxis = level\ngo.level = 4 m",
        "# wait.level = 4 m\nbase.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m\nextra = 55"
    ]
    let outputs: Vec<str> = [
        "base.level = 4 m\nwait.level = 3.5 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 3.5 m\ncap = 5 m\naxis = level\ngo.level = 2 m",
        "base.level = 3 m\nwait.level = 3.5 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\r\nwait.level = 3.5 m\r\ncap = 5 m\r\naxis = level\r\ngo.level = 4 m",
        "base.level = 4 m\n  wait.level = 3.5 m  # café 水\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\ncap = 5 m\nwait.level = 3.5 m\naxis = level\ngo.level = 4 m",
        "# wait.level = 4 m\nbase.level = 4 m\nwait.level = 3.5 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 3.5 m\ncap = 5 m\naxis = level\ngo.level = 4 m\nextra = 55"
    ]
    let refused: Vec<str> = [
        "base.level = 4 m\nwait.level = 3 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 4 cm\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\ngone.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m\nwait.level = 4 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 8 m\naxis = level\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = depth\ngo.level = 4 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m\ncap = 5 m",
        "base.level = 4 m\nwait.level = 4 m\ncap = 5 m\naxis = level\ngo.level = 4 m"
    ]
    let old_good = 0u64
    let new_good = 0u64
    let old_bad = 0u64
    let new_bad = 0u64
    let early_transform = 0u64
    let unsafe = 0u64
    for i in 0u64..8u64 {
        let first = check_edit(good[i],true,1,outputs[i])
        let together = check_edit(good[i],true,2,outputs[i])
        assert first.ok && together.ok && first.digit == together.digit
        old_good += first.rows
        new_good += together.rows
        let before = check_edit(refused[i],i != 7,1,"")
        let after = check_edit(refused[i],i != 7,2,"")
        let cheap = check_edit(refused[i],i != 7,3,"")
        assert !before.ok && !after.ok && !cheap.ok
        old_bad += before.rows
        new_bad += after.rows
        early_transform += cheap.rows
        if check_edit(refused[i],i != 7,0,"").ok { unsafe += 1 }
    }
    assert old_good == 168 && new_good == 84
    assert old_bad == 54 && new_bad == 33 && early_transform == 28
    assert unsafe == 4
    assert check_edit(refused[6],true,4,"").ok
    for extra in ["\ncap", "\naxis==level", "\naxis = level # duplicate", "\nwait.level = 4 m", "\ncap = 5 m"] {
        let latest = good[0].concat(extra)
        assert !check_edit(latest,true,1,"").ok && !check_edit(latest,true,2,"").ok
    }
    let prefix: str = "# é水 wait.level = 4 m\r\n"
    let left = check_edit(prefix.concat(good[3]),true,1,prefix.concat(outputs[3]))
    let right = check_edit(prefix.concat(good[3]),true,2,prefix.concat(outputs[3]))
    assert left.ok && right.ok && left.digit == right.digit
}

@derive(Copy, std.Eq)
priv struct Report { priv x: u64, priv peers: u64, priv outside: bool }

// x=0 is the empty display slot. The chart starts at x=20.
priv fn report(t: u64, mode: u64) -> Report {
    let x = 20 + (290u64 - 20) * t / 5
    if t > 5 {
        if mode == 2 { return Report { x: 290, peers: 1, outside: false } }
        return Report { x: 0, peers: 0, outside: mode == 0 }
    }
    Report { x: x, peers: if t == 5 && (mode == 0 || mode == 3) { 2u64 } else { 1u64 }, outside: false }
}

test "ordinary keyed projection and controls for omitted multiplicity, clipping and clamping" {
    let wants = [
        Report { x: 236, peers: 1, outside: false },
        Report { x: 290, peers: 2, outside: false },
        Report { x: 0, peers: 0, outside: true }
    ]
    let centres: Vec<u64> = [236,290,344]
    for reverse in 0u64..2u64 {
        let wrong: Vec<u64> = [0,0,0,0]
        let lost = 0u64
        for n in 0u64..3u64 {
            let t = n + 4
            let x = 20 + (290u64 - 20) * t / 5
            let y = 190u64 - 4 * (190u64 - 10) / 5
            assert x == centres[n] && y == 46
            if t == 6 { assert x - 6 > 310 }
            let keys: Vec<u64> = if reverse == 0 { [11u64,12u64] } else { [12u64,11u64] }
            let selected = 0u64
            let hits = 0u64
            let top = 0u64
            for key in keys {
                let time = if key == 11 { t } else { 5u64 }
                if key == 11 { selected = key }
                if time == t && t <= 5 {
                    hits += 1
                    top = key
                }
            }
            assert selected == 11 && hits == wants[n].peers
            if t == 5 {
                if top != 11 { lost += 1 }
                if top != 12 { lost += 1 }
            }
            for mode in 0u64..4u64 {
                if report(t,mode) != wants[n] { wrong[mode] += 1 }
            }
        }
        assert wrong == [0u64,2u64,2u64,1u64]
        assert lost == 1
    }
}
```

</details>
