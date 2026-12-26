# Further experiments on Windows

[Findings](evidence.md#after-round-2) · [Run Blood 0.0.21](evidence.md#running-blood-on-this-pc)

Keep each package in its own temporary directory. The ordinary tests need no external package. The encoder and weaving trials use the offline Blood UI package lock. These fixtures ask small precise questions. None contains the Glideboard document reader or the Workspace packages.

## Readers, drawings and input

Nine small experiments. The thresholds are integral, the named rows and positions are fixed and the journey is represented by whether a ferry trip is reported. For nearest changes, distance ten is a test sentinel outside this domain.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "further" }
```

`further_tests.blood`

```blood
namespace further

// Three outcomes for a full, closed, integer-height interval.
// 2 means all heights reach the ribbon, 1 some, 0 none.
priv fn reach(lo: u64, hi: u64, t: u64) -> u64 {
    if t <= lo { 2u64 } else if t > hi { 0u64 } else { 1u64 }
}

priv fn survey(lo: u64, hi: u64, t: u64) -> u64 {
    let yes = 0u64
    let no = 0u64
    for height in lo..(hi+1) {
        if height >= t { yes += 1 } else { no += 1 }
    }
    if no == 0 { 2u64 } else if yes == 0 { 0u64 } else { 1u64 }
}

// (minimum distance, first nearest, last nearest). Distance 10 means none.
priv fn nearest(lo: u64, hi: u64, t: u64, ends_only: bool) -> (u64,u64,u64) {
    let closest = 10u64
    let left = 0u64
    let right = 0u64
    let origin = reach(lo,hi,t)
    for trial in 38..48u64 {
        if (!ends_only || trial == 38 || trial == 47) && reach(lo,hi,trial) != origin {
            let d = if trial < t { t-trial } else { trial-t }
            if d < closest { closest = d; left = trial }
            if d == closest { right = trial }
        }
    }
    (closest,left,right)
}

// Independent search by increasing distance with a different outcome oracle.
priv fn both_sides(lo: u64, hi: u64, t: u64) -> (u64,u64,u64) {
    let origin = survey(lo,hi,t)
    for d in 1..10u64 {
        let left = t-d >= 38 && survey(lo,hi,t-d) != origin
        let right = t+d <= 47 && survey(lo,hi,t+d) != origin
        if left && right { return (d,t-d,t+d) }
        if left { return (d,t-d,t-d) }
        if right { return (d,t+d,t+d) }
    }
    (10u64,0u64,0u64)
}

test "which ribbon setting changes the answer" {
    let cases = 0u64
    let ties = 0u64
    let no_change = 0u64
    let farther = 0u64
    let incomplete = 0u64
    for lo in 38..48u64 {
        for hi in lo..48u64 {
            for t in 38..48u64 {
                assert reach(lo,hi,t) == survey(lo,hi,t)
                let full = nearest(lo,hi,t,false)
                let ends = nearest(lo,hi,t,true)
                let (d,x,y) = full
                let (de,_,_) = ends
                assert full == both_sides(lo,hi,t)
                if x != y { ties += 1 }
                if d == 10 { no_change += 1 }
                if de > d { farther += 1 }
                if de == d && ends != full { incomplete += 1 }
                cases += 1
            }
        }
    }
    assert (cases, ties, no_change) == (550u64,20u64,10u64)
    assert (farther,incomplete) == (464u64,8u64)
    assert nearest(42,46,42,false) == (1u64,43u64,43u64)
    assert nearest(38,45,42,false) == (4u64,38u64,46u64)
}

// Skip both unavailable and invalid bounds before evaluating a hypothetical.
priv fn request_v(lo: Option<u64>, hi: Option<u64>, t: u64) -> Option<u64> {
    let .Some(a) = lo else { return .None }
    let .Some(b) = hi else { return .None }
    if a > b || a < 38 || b > 47 || t < 38 || t > 47 { return .None }
    let (d,_,_) = nearest(a,b,t,false)
    .Some(d)
}

test "insufficient data, invalid arguments and no change" {
    assert request_v(.None, .Some(46), 42) is .None
    assert request_v(.Some(46), .Some(38), 42) is .None
    assert request_v(.Some(47), .Some(47), 42) == .Some(10u64)
    assert request_v(.Some(42), .Some(42), 42) == .Some(1u64)
}

// Use pairs of half-metre integers. The original A is (8,8).
priv fn trace(steps: Vec<u64>) -> (u64,u64,u64) {
    let toggle_misses = 0u64
    let cache_misses = 0u64
    let level_misses = 0u64
    let cached = false
    let last = 999u64
    for i in 0..steps.len() {
        let k = steps[i]
        let expected = k == 0
        let x = if k == 1 { 6u64 } else if k == 4 { 7u64 } else { 8u64 }
        let answer = x == 8 && k != 2 && k != 3
        assert answer == expected
        if x != last { cached = answer }
        last = x
        if (i%2 == 0) != expected { toggle_misses += 1 }
        if cached != expected { cache_misses += 1 }
        if (x == 8) != expected { level_misses += 1 }
    }
    (toggle_misses,cache_misses,level_misses)
}

test "a purely alternating answer cannot pass a repeat" {
    assert trace([0,1,0,2,0,3,0]) == (0u64,2u64,2u64)
    assert trace([0,1,4,0,2,0,3,0]) == (6u64,2u64,2u64)
}

// Response includes candidate keys, the visible time status and truth of
// the ordered predicate. 1=wait, 2=go. Keep keys even for a shared point.
priv fn timed(minutes: Option<u64>) -> Option<(u64,bool,bool)> {
    let .Some(t) = minutes else { return .None }
    let candidates = if t == 5 {3u64} else if t > 5 {0u64} else {1u64}
    .Some((candidates,t>5,t<5))
}

test "retiming affects order and the available targets" {
    let times = [4u64,5,6,4]
    let want = [(1u64,false,true),(3u64,false,false),(0u64,true,false),(1u64,false,true)]
    let cached_errors = 0u64
    let wrong_choice = 0u64
    for i in 0..4u64 {
        let .Some(state) = timed(.Some(times[i])) else { assert false; return }
        assert state == want[i]
        let (keys,outside,sentence) = state
        if !sentence { cached_errors += 1 }
        if keys == 3 {
            for key in [1u64,2u64] {
                assert (keys & key) != 0
                if 2u64 != key { wrong_choice += 1 }
            }
        }
        if outside { assert keys == 0 }
    }
    assert cached_errors == 2 && wrong_choice == 1
    assert timed(.None) is .None
}

// 0..10 half-metres. The screen coordinate of each step is 10 units apart.
priv fn track(lo: i64, hi: i64, by: i64, value: i64, extent: i64) -> bool {
    hi > lo && by > 0 && value >= lo && value <= hi && hi <= extent &&
        (hi-lo)%by == 0 && (value-lo)%by == 0
}

priv fn snap(p: i64) -> i64 {
    if p >= 112 { 0i64 } else if p <= 12 { 10i64 } else { (112-p+5)/10 }
}

test "a press on the edge is not a change to the reading" {
    // Validate grid in quarter metres. Snap in steps of half a metre.
    assert track(0,20,2,8,20) && !track(0,20,2,9,20)
    assert !track(0,20,0,8,20) && !track(0,20,-1,8,20)
    assert !track(0,20,2,8,16)
    let changed = 0u64
    let trials = 0u64
    for j in 0..11u64 {
        let step = j.to_i64()
        let y = 112-10*step
        for k in 0..17u64 {
            let offset = k.to_i64()-8
            let press = y+offset
            if snap(press) != step { changed += 1 }
            assert snap(press - (press-y)) == step
            assert snap(112+offset - (press-y)) == 0
            assert snap(12+offset - (press-y)) == 10
            trials += 1
        }
    }
    assert trials == 187 && changed == 70
    assert snap(107) == 1
}

// Four thread depths (row zero and one, column zero and one).
priv fn global_code(a: u64, b: u64, c: u64, d: u64) -> u64 {
    let out = 0u64
    if a>c { out+=1 }
    if a>d { out+=2 }
    if b>c { out+=4 }
    if b>d { out+=8 }
    out
}

test "depth per thread cannot represent both alternating patterns" {
    let seen: [bool;16] = [false;16]
    let orders = 0u64
    for a in 0..4u64 {
        for b in 0..4u64 {
            for c in 0..4u64 {
                for d in 0..4u64 {
                    if a!=b && a!=c && a!=d && b!=c && b!=d && c!=d {
                        seen[global_code(a,b,c,d)] = true
                        orders+=1
                    }
                }
            }
        }
    }
    assert orders == 24
    for i in 0..16u64 {
        assert seen[i] == (i!=6 && i!=9)
    }
}

test "a local over or under choice does not change another crossing" {
    let cases = 0u64
    for code in 0..16u64 {
        for target in 0..4u64 {
            let updated = code ^ (1u64 << target)
            for inspect in 0..4u64 {
                let mask = 1u64 << inspect
                assert ((code & mask) != (updated & mask)) == (target == inspect)
            }
            cases+=1
        }
    }
    assert cases == 64
}

// Print study. Use real division, including for integral counts.
test "more than six petals still have a positive width" {
    for n in [6u64, 10u64, 16u64] {
        let count = n.to_f64()
        let width = 6.0/count
        let sector = 360.0/count
        assert width > 0.0 && width*count == 6.0
        assert sector*count == 360.0
        if n == 16 {
            assert width == 0.375 && sector == 22.5
            assert 6u64/n == 0 && 360u64/n == 22
        }
    }
}

// The same quay occurs twice. True means a ferry report, false a denial,
// and absent means the speaker supplied no account of that leg.
priv fn heard(leg: u64, speaker: u64) -> Option<bool> {
    if speaker == 0 { .Some(leg == 0) }
    else if leg == 0 { .Some(false) }
    else { .None }
}

test "an absent account is different from a denial" {
    let orders = [[0u64,1u64],[1u64,0u64]]
    let merged = 0u64
    let inherited = 0u64
    let key_errors = 0u64
    for order in orders {
        for leg in 0..2u64 {
            let target = if order[0]==leg {order[0]} else {order[1]}
            for voice in 0..2u64 {
                let actual = heard(target,voice)
                let want = heard(leg,voice)
                if actual != want { key_errors += 1 }
                if heard(order[0],voice) != want { merged += 1 }
                let fallback = if actual is .None { heard(target,0) } else { actual }
                if fallback != want { inherited += 1 }
            }
        }
    }
    assert (key_errors,merged,inherited) == (0u64,4u64,2u64)
    assert heard(0,1) == .Some(false)
    assert heard(1,1) is .None
}
```

</details>

## Ordering when the frame is crowded

Three encoder tests. Assign rectangles with the pinned stroke and triangle ranks directly. This isolates their order. It does not open a window.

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

priv fn collide(count: u64, overlap: bool) -> (u64, u64) {
    let bands = ui.engine.DrawBands {}
    let clip = ui.Rect.new(0.0,0.0,100.0,100.0)
    let left = ui.Rect.new(4.0,5.0,32.0,16.0)
    let right = ui.Rect.new(50.0,5.0,32.0,16.0)
    let missed = 0u64
    for i in 0..count {
        let a = ui.engine.band_place_rect(mut bands,false,3u8,left,clip)
        let b = ui.engine.band_place_rect(mut bands,false,1u8,if overlap {left} else {right},clip)
        if a >= b && overlap { missed += 1 }
    }
    let next = ui.engine.band_place_rect(mut bands,true,3u8,left,clip)
    let top = ui.engine.band_place_rect(mut bands,true,1u8,left,clip)
    assert next == 0 && top == 1
    (ui.engine.band_current(bands,false).to_u64(), missed)
}

test "when two overlapping kinds have to reverse their normal order" {
    for n in [0u64,1,254,255] {
        assert collide(n,true) == (n,0u64)
    }
    assert collide(256,true) == (255u64,1u64)
}

test "disjoint rectangles do not require a reversal" {
    assert collide(256,false) == (0u64,0u64)
}

test "the count of marks alone cannot decide if the order fits" {
    let n = 256u64
    let (_, bad) = collide(n,true)
    let (_, ok) = collide(n,false)
    assert bad == 1 && ok == 0
    assert n < 4096
}
```

</details>

## Native threads

Headless application with no listener for user edits. See [build, rendering and pixel check](evidence.md#a-woven-page-drawn-by-blood).

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package {
    name: "weave"
    entry: "weave.main"
    caps: []
    deps: [Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }]
}
```

`weave.blood`

```blood
namespace weave

@derive(Copy, Eq) enum Msg { Idle }
@derive(Copy) struct State { ready: bool = true }

priv fn stroke(mut c: ui.canvas.Ctx, horiz: bool, x: f32, y: f32, half: f32, d: f32, w: f32, color: ui.Color) {
    let st = ui.canvas.StrokeStyle { width: w, ink: color }
    if horiz {
        c.line(ui.canvas.Pt.new(x-half,y+d),ui.canvas.Pt.new(x+half,y+d),st)
    } else {
        c.line(ui.canvas.Pt.new(x+d,y-half),ui.canvas.Pt.new(x+d,y+half),st)
    }
}

priv fn ribbon(mut c: ui.canvas.Ctx, horiz: bool, x: f32, y: f32, half: f32) {
    let blue = ui.Color.srgb(26u8,89u8,113u8,1.0)
    let gold = ui.Color.srgb(227u8,108u8,55u8,1.0)
    let edge = if horiz {ui.Color.srgb(16u8,53u8,68u8,1.0)} else {ui.Color.srgb(126u8,55u8,39u8,1.0)}
    let line = if horiz {ui.Color.srgb(123u8,198u8,197u8,1.0)} else {ui.Color.srgb(255u8,216u8,136u8,1.0)}
    stroke(mut c,horiz,x,y,half,0.0,28.0,edge)
    stroke(mut c,horiz,x,y,half,0.0,26.0,if horiz {blue} else {gold})
    stroke(mut c,horiz,x,y,half,-9.0,1.5,line)
    stroke(mut c,horiz,x,y,half,9.0,1.5,line)
}

priv fn swatch(mut c: ui.canvas.Ctx, x: f32, y: f32, code: u64) {
    let offsets: [f32; 2] = [-19.0,19.0]
    for dy in offsets { ribbon(mut c,true,x,y+dy,51.0) }
    for dx in offsets { ribbon(mut c,false,x+dx,y,51.0) }
    for row in 0..2u64 {
        for col in 0..2u64 {
            let bit = 1u64 << (row*2 + col)
            if (code & bit) != 0 {
                ribbon(mut c,true,x+offsets[col],y+offsets[row],16.0)
            }
        }
    }
}

fn row_of_four(mut c: ui.canvas.Ctx, start: u64) {
    for i in 0..4u64 { swatch(mut c,72.0+128.0*i.to_f32(),64.0,start+i) }
}

fn draw(s: State, mut v: ui.View<Msg>) {
    let page = v.style(ui.Style { bg: .Some(ui.Color.srgb(248u8,243u8,225u8,1.0)) })
    let size = ui.Size { w:528.0,h:128.0 }
    v.col("field",ui.Box { h:.Fill,style:page }) { mut v =>
        v.canvas("first",size,|mut c,_| {row_of_four(mut c,0)})
        v.canvas("second",size,|mut c,_| {row_of_four(mut c,4)})
        v.canvas("third",size,|mut c,_| {row_of_four(mut c,8)})
        v.canvas("fourth",size,|mut c,_| {row_of_four(mut c,12)})
    }
}

fn on(mut s: State,move msg: Msg,move cmds: ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    s.ready = true
    move cmds
}

pub fn main() -> u8 {
    provide { ui.WindowHost } { ui.run("Crossings",528.0,512.0,State {},draw,on) }
}
```

</details>

## Questions and gestures

Four tests of drag sampling, independent attribution, the question a change answers and reach at the edges of a constrained guide. These are finite models.

<details>
<summary>Show the two files</summary>

`package.blood`

```blood
Package { name: "queries" }
```

`queries_tests.blood`

```blood
namespace queries

priv fn on_grid(y: i64) -> i64 {
    if y >= 112 { 0i64 } else if y <= 12 { 10i64 } else { (117-y)/10 }
}

priv fn finish(events: Vec<i64>, release: i64, cancel: bool, mode: u64) -> Option<i64> {
    let last = 80i64
    let step = 4i64
    for value in events {
        step = on_grid(112-10*step+value-last)
        last = value
    }
    if cancel { return .None }
    if mode == 1 { return .Some(on_grid(last-8)) }
    if mode == 2 { return .Some(on_grid(112-10*step+release-last)) }
    .Some(on_grid(release-8))
}

test "release should be independent of the last preview" {
    let long: Vec<i64> = [76,72,68,64,60,56,52,48]
    let final_steps = [8i64,7,5]
    for mode in 0..3u64 {
        assert finish([40],40,false,mode) == .Some(8i64)
        assert finish(long,40,false,mode) == .Some(final_steps[mode])
    }
    assert finish(long,40,true,0) is .None
}

test "each source voice needs an independent answer key" {
    // Four cells, row major. 0 absent, 1 no, 2 yes.
    let expected = [2u64,1,1,0]
    let swapped = [1u64,1,2,0]
    let changed = 0u64
    let key_errors = 0u64
    let place_errors = 0u64
    let inherited = 0u64
    for order in [[0u64,1],[1u64,0]] {
        for row in 0..2u64 {
            let selected = if order[0] == row {order[0]} else {order[1]}
            for speaker in 0..2u64 {
                let actual = swapped[2*selected+speaker]
                if actual != expected[2*row+speaker] { changed += 1 }
                if actual != swapped[2*row+speaker] { key_errors += 1 }
                if actual != swapped[2*order[0]+speaker] { place_errors += 1 }
                if actual == 0 && swapped[2*selected] != 0 { inherited += 1 }
            }
        }
    }
    assert (key_errors,place_errors,inherited) == (0u64,4u64,2u64)
    assert changed == 4
}

// ribbon step 0..9 corresponds to 38..47 m. Bits encode all nearest ties.
priv fn distance(a: u64, b: u64) -> u64 { if a>b { a-b } else { b-a } }

priv fn closest(mask: u64, at: u64) -> u64 {
    let best = 10u64
    let out = 0u64
    for i in 0..10u64 {
        let flag = 1u64 << i
        if (mask & flag) != 0 {
            let d = distance(i,at)
            if d < best { best = d; out = 0 }
            if d == best { out = out | flag }
        }
    }
    out
}

test "changing the label and answering a chosen question can differ" {
    let reachable = 0u64
    let offered = 0u64
    let rows = 0u64
    let extra = 0u64
    let apart = 0u64
    let same = 0u64
    for lo in 0..10u64 {
        for hi in lo..10u64 {
            let masks = [0u64,0u64,0u64]
            let labels: [u64;10] = [0u64;10]
            for step in 0..10u64 {
                let k = if step <= lo {2u64} else if step <= hi {1u64} else {0u64}
                masks[k] = masks[k] | (1u64 << step)
                labels[step] = k
                if step == 0 || labels[step-1] != k { rows += 1 }
            }
            for t in 0..10u64 {
                let k = labels[t]
                let any_change = closest(1023u64 ^ masks[k],t)
                let flip = if k == 2 {any_change} else {closest(masks[2],t)}
                if any_change == flip { same += 1 }
                else if (any_change & flip) == 0 { apart += 1 }
                else { extra += 1 }
                let neighbours = 0u64
                for j in 0..10u64 {
                    if labels[j] != k {
                        if (j>0 && labels[j-1] == k) || (j<9 && labels[j+1] == k) {
                            neighbours = neighbours | (1u64 << j)
                        }
                    }
                }
                assert closest(neighbours,t) == any_change
                for goal in 0..3u64 {
                    if k != goal && masks[goal] != 0 {
                        reachable += 1
                        let start = if goal == 2 {0u64} else if goal == 1 {lo+1} else {hi+1}
                        let end = if goal == 2 {lo} else if goal == 1 {hi} else {9u64}
                        let clamped = if t < start {start} else if t > end {end} else {t}
                        let best = closest(masks[goal],t)
                        assert best == (1u64 << clamped)
                        if (best & any_change) != 0 { offered += 1 }
                    }
                }
            }
        }
    }
    assert (reachable,offered,rows) == (900u64,560u64,145u64)
    assert (same,apart,extra) == (360u64,170u64,20u64)
}

test "limited pointer travel can lose one end of a straight guide" {
    let margins = [0i64,3,4,8]
    let expected = [63u64,9,0,0]
    for k in 0..4u64 {
        let p = margins[k]
        let lost = 0u64
        let presses = 0u64
        for j in 1..10u64 {
            let centre = 112 - 10*j.to_i64()
            for offset in 0..17u64 {
                let d = offset.to_i64()-8
                assert on_grid(centre+d-d) == j.to_i64()
                let seen: [bool;11] = [false;11]
                for move_ix in 0..(101+2*p.to_u64()) {
                    let y = 12 - p + move_ix.to_i64()
                    seen[on_grid(y-d).to_u64()] = true
                }
                let complete = true
                for v in seen { if !v { complete=false } }
                let by_ends = on_grid(12-p-d)==10 && on_grid(112+p-d)==0
                assert by_ends == complete
                if !complete { lost+=1 }
                presses += 1
            }
        }
        assert presses == 153 && lost == expected[k]
    }
}
```

</details>

## The host can change ordering

One test using the actual native band assignment function. Use the same package lock as in the other UI trials.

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

priv fn native_prefix(extra: f32) -> (u32,u32,u32,u32) {
    let clip = ui.Rect.new(0.0,0.0,200.0,10.0)
    let bands = ui.engine.DrawBands {}
    let same = ui.Rect.new(180.0,1.0,2.0,2.0)
    for i in 0..254u64 {
        let before = ui.engine.band_place_rect(mut bands,false,3u8,same,clip)
        let after = ui.engine.band_place_rect(mut bands,false,1u8,same,clip)
        assert after > before
    }
    for i in 0..15u64 {
        let at = ui.Rect.new(10.0*i.to_f32(),1.0,2.0,2.0)
        let retained = ui.engine.band_place_rect(mut bands,false,3u8,at,clip)
        assert retained == 254
    }
    let last = ui.Rect.new(extra,1.0,2.0,2.0)
    let host = ui.engine.band_place_rect(mut bands,false,3u8,last,clip)
    let opening = ui.Rect.new(145.0,1.0,2.0,2.0)
    let overlap = ui.Rect.new(160.0,1.0,2.0,2.0)
    let first = ui.engine.band_place_rect(mut bands,false,1u8,opening,clip)
    let line = ui.engine.band_place_rect(mut bands,false,3u8,overlap,clip)
    let face = ui.engine.band_place_rect(mut bands,false,1u8,overlap,clip)
    (host,first,line,face)
}

test "the same number of free bands can give different answers" {
    assert native_prefix(150.0) == (254u32,255u32,255u32,255u32)
    assert native_prefix(5.0) == (254u32,254u32,254u32,255u32)
}
```

</details>

## Ordering whole ribbons

For the second run replace just `swatch` in [Native threads](#native-threads) with this function. Build the same entry with `-o alternate.exe`, then run that executable in the same way. Its PNG matched the original. See the [evidence](evidence.md#challenge-the-new-ideas).

```blood
priv fn swatch(mut c: ui.canvas.Ctx, x: f32, y: f32, code: u64) {
    let offsets: [f32; 2] = [-19.0,19.0]
    let alternating = code == 6 || code == 9
    // If the two mixed constraints disagree, restore one crossing at the end.
    let top = if alternating {0u64} else {code & 3u64}
    let bottom = code >> 2u64
    let mixed = if bottom == 1 || bottom == 2 {bottom} else {top}
    let first = if mixed == 2 {1u64} else {0u64}
    if top == 0 { ribbon(mut c,true,x,y-19.0,51.0) }
    if bottom == 0 { ribbon(mut c,true,x,y+19.0,51.0) }
    ribbon(mut c,false,x+offsets[first],y,51.0)
    if top == 1 || top == 2 { ribbon(mut c,true,x,y-19.0,51.0) }
    if bottom == 1 || bottom == 2 { ribbon(mut c,true,x,y+19.0,51.0) }
    ribbon(mut c,false,x+offsets[1u64-first],y,51.0)
    if top == 3 { ribbon(mut c,true,x,y-19.0,51.0) }
    if bottom == 3 { ribbon(mut c,true,x,y+19.0,51.0) }
    if alternating { ribbon(mut c,true,x+offsets[1u64-first],y-19.0,16.0) }
}
```

## Third round independent tests

Run these suites separately. Use the same UI lock as for the band probes. Each tester received the proposed mechanisms, claims and baseline fixtures. The two testers did not see one another's tests or the proposers' proofs. See [scopes and results](checks.md#round-3).

## Order, questions and release

Five tests for the established alternatives. The overlap and capacity functions use Blood UI. Picking and drag events are modelled.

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

`trial_tests.blood`

```blood
namespace probe

// Mimic the rank order by traversing back to front. IDs 0,1 horizontal and 2,3 vertical.
priv fn coverage(depth: [u64;4]) -> u64 {
    let mask = 0u64
    for level in 0..10u64 {
        for strip in 0..4u64 {
            if depth[strip] == level {
                if strip == 0 { mask = mask | 3u64 }
                if strip == 1 { mask = mask | 12u64 }
                if strip == 2 { mask = mask & 10u64 }
                if strip == 3 { mask = mask & 5u64 }
            }
        }
    }
    mask
}

priv fn row_rank(code: u64) -> u64 {
    if code == 3 { 8u64 } else if code == 0 { 0u64 } else { 4u64 }
}

priv fn ribbon(mut c: ui.canvas.Ctx, x: f32, y: f32, half: f32, horiz: bool) {
    let ink = if horiz { ui.Color.srgb(26u8,89u8,113u8,1.0) } else { ui.Color.srgb(227u8,108u8,55u8,1.0) }
    let offsets: [f32;4] = [0.0,0.0,-9.0,9.0]
    let size: [f32;4] = [28.0,26.0,1.5,1.5]
    for i in 0..4u64 {
        let v = offsets[i]
        let style = ui.canvas.StrokeStyle { width:size[i], ink:ink }
        if horiz { c.line(ui.canvas.Pt.new(x-half,y+v),ui.canvas.Pt.new(x+half,y+v),style) }
        else { c.line(ui.canvas.Pt.new(x+v,y-half),ui.canvas.Pt.new(x+v,y+half),style) }
    }
}

priv fn paint(x: f32, order: [u64;4], patch: u64) -> u64 {
    let c = ui.canvas.Ctx.new(ui.Rect.new(0.0,0.0,528.0,128.0),0u64)
    let y = 64.0f32
    for level in 0..10u64 {
        if order[0] == level { ribbon(mut c,x,y-19.0,51.0,true) }
        if order[1] == level { ribbon(mut c,x,y+19.0,51.0,true) }
        if order[2] == level { ribbon(mut c,x-19.0,y,51.0,false) }
        if order[3] == level { ribbon(mut c,x+19.0,y,51.0,false) }
    }
    for k in 0..4u64 {
        if (patch & (1u64 << k)) != 0 {
            let sx = if k%2 == 0 { x-19.0 } else { x+19.0 }
            let sy = if k<2 { y-19.0 } else { y+19.0 }
            ribbon(mut c,sx,sy,16.0,true)
        }
    }
    c.len()
}

test "whole and patched orders plus native line counts" {
    let masks: [bool;16] = [false;16]
    let orders = 0u64
    let fault = 0u64
    for a in 0..4u64 {
        for b in 0..4u64 {
            if b == a { continue }
            for c in 0..4u64 {
                if c == a || c == b { continue }
                let d = 6u64 - a - b - c
                let mask = coverage([a,b,c,d])
                masks[mask] = true
                if ((mask & 1) != 0) != (a<c) { fault += 1 }
                orders += 1
            }
        }
    }
    assert orders == 24 && fault == 24
    let original = 0u64
    let proposed = 0u64
    let bare_faults = 0u64
    let col_faults = 0u64
    for target in 0..16u64 {
        assert masks[target] == (target != 6 && target != 9)
        let top = target%4
        let lower = target/4
        let mixed_a = top == 1 || top == 2
        let mixed_b = lower == 1 || lower == 2
        let repair = if mixed_a && mixed_b && top != lower { top } else { 0u64 }
        let right_first = if mixed_b { lower == 2 } else { top == 2 }
        let left = if right_first { 6u64 } else { 2u64 }
        let right = 8u64 - left
        let u = if repair == 0 { row_rank(top) } else { 0u64 }
        let v = 1u64 + row_rank(lower)
        let depth: [u64;4] = [u,v,left,right]
        let made = coverage(depth)
        assert (made | repair) == target
        if made != target { bare_faults += 1 }
        if repair != 0 && (coverage([u,v,right,left]) | repair) != target { col_faults += 1 }
        let control: [u64;4] = [0u64,1u64,2u64,3u64]
        assert (coverage(control) | target) == target
        let x = 72.0f32 + 128.0f32*(target%4).to_f32()
        original += paint(x,control,target)
        proposed += paint(x,depth,repair)
    }
    assert original == 384 && proposed == 264
    assert bare_faults == 2 && col_faults == 2
    // Blue channel over black. Horizontal has 1, vertical 0.
    for alpha in [0.5f64,1.0f64] {
        let true_order = alpha + (1.0-alpha)*0.0
        let repeated = alpha + (1.0-alpha)*((1.0-alpha)*alpha)
        if alpha == 0.5 { assert true_order == 0.5 && repeated == 0.625 }
        else { assert true_order == repeated }
    }
}

// Encode complete nearest sets as bitsets on indices 0..9 for metres 38..47.
priv fn table(lo: u64, hi: u64, t: u64, guaranteed: bool) -> u64 {
    let values: [u64;10] = [0;10]
    for i in 0..10u64 {
        let hits = 0u64
        for h in lo..(hi+1) { if h >= i { hits += 1 } }
        if hits == hi-lo+1 { values[i] = 2 }
        else if hits > 0 && !guaranteed { values[i] = 1 }
    }
    let nearest = 10u64
    let result = 0u64
    for i in 0..10u64 {
        if values[i] == values[t] { continue }
        let d = if i < t { t-i } else { i-t }
        if d < nearest { nearest = d; result = 0 }
        if d == nearest { result = result | (1u64 << i) }
    }
    result
}

priv fn boundaries(lo: u64, hi: u64, t: u64, guaranteed: bool) -> u64 {
    if t <= lo {
        if lo == 9 { return 0u64 }
        return 1u64 << (lo+1)
    }
    if guaranteed { return 1u64 << lo }
    if t > hi { return 1u64 << hi }
    if hi == 9 || t-lo < hi+1-t { return 1u64 << lo }
    if t-lo > hi+1-t { return 1u64 << (hi+1) }
    (1u64 << lo) | (1u64 << (hi+1))
}

test "category and guarantee have different nearest changes" {
    let same = 0u64
    let empty = 0u64
    let apart = 0u64
    let extra = 0u64
    for lo in 0..10u64 {
        for hi in lo..10u64 {
            for t in 0..10u64 {
                let category = table(lo,hi,t,false)
                let guarantee = table(lo,hi,t,true)
                assert category == boundaries(lo,hi,t,false)
                assert guarantee == boundaries(lo,hi,t,true)
                if category == guarantee {
                    same += 1
                    if category == 0 { empty += 1 }
                } else if (category & guarantee) == 0 { apart += 1 }
                else { assert (category & guarantee) == guarantee; extra += 1 }
            }
        }
    }
    assert same == 360 && empty == 10 && apart == 170 && extra == 20
    assert table(0,7,4,false) == 257 && table(0,7,4,true) == 1
    assert table(0,7,7,false) == 256 && table(0,7,7,true) == 1
}

priv fn put(mut b: ui.engine.DrawBands, x: f32, rank: u8) -> u32 {
    ui.engine.band_place_rect(mut b,false,rank,ui.Rect.new(x,1.0,2.0,2.0),ui.Rect.new(0.0,0.0,200.0,10.0))
}

test "native host bounds and the last available band" {
    let bands = ui.engine.DrawBands {}
    let disjoint = ui.engine.DrawBands {}
    let advanced = 0u64
    for i in 0..256u64 {
        let a = put(mut bands,180.0,3u8)
        let b = put(mut bands,180.0,1u8)
        if b > a { advanced += 1 }
        assert (b > a) == (i < 255)
        assert put(mut disjoint,180.0,3u8) == 0 && put(mut disjoint,140.0,1u8) == 0
    }
    assert advanced == 255 && ui.engine.band_current(bands,false) == 255
    for last in [150i64,5i64] {
        let state = ui.engine.DrawBands {}
        let reversals = 0u64
        let records = 0u64
        for i in 0..254u64 {
            assert put(mut state,180.0,3u8) == i.to_u32()
            assert put(mut state,180.0,1u8) == i.to_u32()+1
            records += 2
            reversals += 1
        }
        // Keep the true positions even when the native placement merges bounds.
        for i in 0..16u64 {
            let x = if i < 15 { i.to_i64()*10 } else { last }
            if x < 147 && x+2 > 145 { reversals += 1 }
            assert put(mut state,x.to_f32(),3u8) == 254
            records += 1
        }
        assert records == 524 && ui.engine.band_current(state,false) == 254
        let a = put(mut state,145.0,1u8)
        let b = put(mut state,160.0,3u8)
        let c = put(mut state,160.0,1u8)
        reversals += 1
        assert reversals == 255
        if last == 150 { assert a == 255 && b == 255 && c == 255 }
        else { assert a == 254 && b == 254 && c == 255 }
    }
}

priv fn gesture(moves: Vec<i64>, release: i64, cancel: bool) -> (i64,i64,i64,i64,str) {
    let bytes = "later.east = 2 m"
    let last = 80i64
    let rounded = 4i64
    let last_preview = 4i64
    for y in moves {
        rounded += (last-y+5)/10
        last = y
        last_preview = (112-(y-8)+5)/10
    }
    if cancel { return (0i64,4i64,last_preview,rounded,bytes) }
    rounded += (last-release+5)/10
    let requested = (112-(release-8)+5)/10
    (1i64,requested,last_preview,rounded,"later.east = $requested half-metres")
}

test "release position and press offset versus stale previews and accumulated event snapping" {
    let a = gesture([40],40,false)
    let many:Vec<i64> = [76,72,68,64,60,56,52,48]
    let b = gesture(many,40,false)
    let cancel = gesture(many,40,true)
    assert a.0 == 1 && b.0 == 1 && a.1 == 8 && b.1 == 8 && a.4 == b.4
    assert a.2 == 8 && b.2 == 7
    assert a.3 == 8 && b.3 == 5
    assert cancel.0 == 0 && cancel.4 == "later.east = 2 m"
    assert gesture(many,50,false).1 == 7
    // A distinct model takes the displacement from the last snapped geometric point.
    let position = 4i64
    for y in [76i64,72i64,68i64,64i64,60i64,56i64,52i64,48i64,40i64] {
        let grab_y = 120 - 10*position
        let delta = grab_y - y
        if delta >= 0 { position += (delta+5)/10 }
        else { position -= (-delta+5)/10 }
    }
    assert position == 8
}

test "native reference overlap on the original rectangle and clip" {
    let state = ui.engine.DrawBands {}
    let r = ui.Rect.new(4.0,5.0,32.0,16.0)
    let clip = ui.Rect.new(0.0,0.0,100.0,100.0)
    for i in 0..256u64 {
        let before = ui.engine.band_place_rect(mut state,false,3u8,r,clip)
        let after = ui.engine.band_place_rect(mut state,false,1u8,r,clip)
        assert before == i.to_u32()
        if i < 255 { assert after == before + 1 } else { assert after == before }
    }
}
```

</details>

## Reach, placement and answers

Five tests for the new alternatives. All ranges, accounts and positions are fictional.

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

`trial_tests.blood`

```blood
namespace probe

// Outcomes 0,1,2 are none, some, all. A request for 3 asks for any change.
priv fn accepts(x: u64, old: u64, ask: u64) -> bool { x != old && (x == ask || ask == 3) }
priv fn gap(a: u64, b: u64) -> u64 { if a > b { a-b } else { b-a } }

// Standard control. Every admissible setting competes, including ties.
priv fn plain(values: Vec<u64>, at: u64, ask: u64) -> u64 {
    let result = 0u64
    let dist = values.len()
    for i in 0u64..values.len() {
        if accepts(values[i],values[at],ask) {
            let d = gap(at,i)
            if d < dist { result = 0; dist = d }
            if d == dist { result = result | (1u64 << i) }
        }
    }
    result
}

@derive(Copy)
priv struct RangeRow { priv first: u64, priv last: u64, priv value: u64 }

priv fn groups(values: Vec<u64>) -> Vec<RangeRow> {
    let result: Vec<RangeRow> = []
    let start = 0u64
    for i in 1u64..values.len() {
        if values[i-1] != values[i] {
            result.push(RangeRow { first:start, last:i-1, value:values[i-1] })
            start = i
        }
    }
    result.push(RangeRow { first:start, last:values.len()-1, value:values[start] })
    result
}

priv fn grouped(rows: Vec<RangeRow>, value: u64, at: u64, ask: u64) -> u64 {
    let nearest = 100u64
    let result = 0u64
    for r in rows {
        if !accepts(r.value,value,ask) { continue }
        let j = if at < r.first { r.first } else { r.last }
        let d = gap(j,at)
        if d <= nearest {
            if d < nearest { result = 0 }
            nearest = d
            result = result | (1u64 << j)
        }
    }
    result
}

priv fn neighbours(r: RangeRow, at: u64, n: u64) -> (u64,u64) {
    let count = 0u64
    let result = 0u64
    let left = at-r.first+1
    let right = r.last-at+1
    if r.first > 0 {
        count += 1
        if r.last+1 == n || left <= right { result = 1u64 << (r.first-1) }
    }
    if r.last+1 < n {
        count += 1
        if r.first == 0 || right <= left { result = result | (1u64 << (r.last+1)) }
    }
    (result,count)
}

priv fn outward(v: Vec<u64>, at: u64) -> (u64,u64) {
    let probes = 0u64
    for d in 1u64..v.len() {
        let result = 0u64
        if d <= at {
            probes += 1
            if v[at-d] != v[at] { result = 1u64 << (at-d) }
        }
        if at+d < v.len() {
            probes += 1
            if v[at+d] != v[at] { result = result | (1u64 << (at+d)) }
        }
        if result != 0 { return (result,probes) }
    }
    (0u64,probes)
}

test "kite table, neighbouring changes and named requests with both sides of ties" {
    let requests = 0u64
    let possible = 0u64
    let represented = 0u64
    let comparisons = 0u64
    let probes = 0u64
    let candidates = 0u64
    let ties = 0u64
    let constant = 0u64
    let labels = 0u64
    let states = 0u64
    for lo in 38u64..48u64 {
        for hi in lo..48u64 {
            let table: Vec<u64> = []
            for t in 38u64..48u64 {
                let reached = 0u64
                for h in lo..(hi+1) { if h >= t { reached += 1 } }
                let state = if reached == 0 { 0u64 } else if reached == hi-lo+1 { 2u64 } else { 1u64 }
                let fast = if t > hi { 0u64 } else if lo >= t { 2u64 } else { 1u64 }
                assert state == fast
                table.push(state)
                states += 1
            }
            let runs = groups(table)
            comparisons += table.len()-1
            labels += runs.len()
            for r in runs {
                for at in r.first..(r.last+1) {
                    let target = plain(table,at,3)
                    let (near,n) = neighbours(r,at,table.len())
                    let (round_trip,p) = outward(table,at)
                    assert target == near && near == round_trip
                    candidates += n
                    probes += p
                    if target == 0 { constant += 1 } else if (target & (target-1)) != 0 { ties += 1 }
                    for ask in 0u64..3u64 {
                        if ask == table[at] { continue }
                        let answer = plain(table,at,ask)
                        assert grouped(runs,table[at],at,ask) == answer
                        requests += 1
                        if answer != 0 { possible += 1 }
                        if (target & answer) != 0 { represented += 1 }
                    }
                }
            }
            if lo == 38 && hi == 45 { assert plain(table,4,3) == 257 }
            if lo == 38 && hi == 46 {
                assert plain(table,4,3) == 1
                assert plain(table,4,0) == 512
            }
        }
    }
    assert states == 550 && ties == 20 && constant == 10
    assert requests == 1100 && possible == 900 && represented == 560
    assert comparisons == 495 && probes == 2350 && candidates == 660 && labels == 145
}

test "all ternary sequences through length six with disjoint repeats" {
    let size = 1u64
    let checked = 0u64
    for n in 1u64..7u64 {
        size *= 3
        for code in 0u64..size {
            let raw = code
            let v: Vec<u64> = []
            for _index in 0u64..n {
                v.push(raw % 3)
                raw = raw / 3
            }
            let rs = groups(v)
            for r in rs {
                for j in r.first..(r.last+1) {
                    let (near,_) = neighbours(r,j,n)
                    assert near == plain(v,j,3)
                    for ask in 0u64..3u64 { assert grouped(rs,v[j],j,ask) == plain(v,j,ask) }
                    checked += 1
                }
            }
        }
    }
    assert checked == 6015
    let aba: Vec<u64> = [0,1,0]
    assert plain(aba,2,3) == 2 && plain(aba,1,0) == 5
}

test "all 36 ferry tables under shared and independent expectations" {
    // 0=no 1=yes 2=absent. Slots are outward Lina, outward Omar, return Lina, return Omar.
    let answers: Vec<u64> = [1,0,0,2]
    let shared_accepts = 0u64
    let manual_accepts = 0u64
    let mutations = 0u64
    for n in 0u64..36u64 {
        let t = [n%2, (n/2)%3, (n/6)%2, n/12]
        let shared = 0u64
        let manual = 0u64
        let first_only = 0u64
        let inherited = 0u64
        for first in 0u64..2u64 {
            for leg in 0u64..2u64 {
                let selected = if first == leg { first } else { 1u64-first }
                for voice in 0u64..2u64 {
                    let index = 2*leg + voice
                    let actual = t[2*selected+voice]
                    if actual != t[index] { shared += 1 }
                    if actual != answers[index] { manual += 1 }
                    if t[2*first+voice] != t[index] { first_only += 1 }
                    if actual == 2 && t[2*selected] != t[index] { inherited += 1 }
                }
            }
        }
        if t[1] == 0 && t[3] == 2 && first_only == 4 && inherited == 2 {
            if shared == 0 { shared_accepts += 1 }
            if manual == 0 { manual_accepts += 1 }
            if t[0] == 0 && t[2] == 1 {
                assert manual == 4 && shared == 0
                mutations += 1
            }
        }
    }
    assert shared_accepts == 2 && manual_accepts == 1 && mutations == 1
}

priv fn step_at(u: i64) -> u64 {
    if u < 5 { 0u64 } else if u >= 95 { 10u64 } else { ((u+5)/10).to_u64() }
}

test "every pointer position from each legal interior grip under nine hard travel limits" {
    let missed: Vec<u64> = []
    for m in 0u64..9u64 {
        let p = m.to_i64()
        let lost = 0u64
        let starts = 0u64
        for j in 1u64..10u64 {
            for k in 0u64..17u64 {
                let d = k.to_i64()-8
                let press = 10*j.to_i64()+d
                assert press >= 0 && press <= 100 && step_at(press-d) == j
                starts += 1
                let seen = 0u64
                for t in 0u64..(101u64+2*m) {
                    let u = t.to_i64()-p
                    seen = seen | (1u64 << step_at(u-d))
                }
                let complete = seen == 2047
                let ends = step_at(0-p-d) == 0 && step_at(100+p-d) == 10
                assert complete == ends
                if !complete { lost += 1 }
            }
        }
        assert starts == 153
        missed.push(lost)
    }
    assert missed == [63u64,45,27,9,0,0,0,0,0]
    // u=112-y and d=-8 in model space.
    assert step_at(112-80+8) == 4
    assert step_at(112-112+8) == 1
    assert step_at(112-120+8) == 0
    assert step_at(5) == 1 && step_at(95) == 10
}

priv fn patches(code: u64, height: u64) -> u64 {
    let left_only = 0u64
    let right_only = 0u64
    for r in 0u64..height {
        let pair = (code >> (2*r)) & 3u64
        if pair == 1 { left_only += 1 }
        if pair == 2 { right_only += 1 }
    }
    if left_only < right_only { left_only } else { right_only }
}

// Minimum Hamming distance to a realizable complete-ribbon pattern.
// For a chosen earlier column each row may be behind, between or above.
priv fn closest_whole(code: u64, height: u64) -> u64 {
    let limit = 1u64
    for _row in 0u64..height { limit *= 3 }
    let best = 100u64
    for col in 0u64..2u64 {
        for position in 0u64..limit {
            let slots = position
            let wrong = 0u64
            for r in 0u64..height {
                let place = slots%3
                slots = slots/3
                let want = (code >> (2*r)) & 3u64
                let got = if place == 2 { 3u64 } else { place << col }
                if (got & 1u64) != (want & 1u64) { wrong += 1 }
                if (got & 2u64) != (want & 2u64) { wrong += 1 }
            }
            if wrong < best { best = wrong }
        }
    }
    best
}

test "minimum patch count and real canvas capacity for two-column ribbons" {
    for height in 2u64..5u64 {
        let patterns = 1u64 << (2*height)
        for code in 0u64..patterns {
            assert patches(code,height) == closest_whole(code,height)
        }
    }
    let ref_count = 0u64
    let simple = 0u64
    let demand = 0u64
    let ctx = ui.canvas.Ctx.new(ui.Rect.new(0.0,0.0,400.0,400.0),0u64)
    let style = ui.canvas.StrokeStyle.plain(ui.Color.srgb(0u8,80u8,96u8,1.0))
    for code in 1u64..15u64 {
        let lines = 4*(4+patches(code,2))
        demand += lines
        ref_count += 16
        simple += 16
        for k in 0u64..4u64 {
            if (code & (1u64 << k)) != 0 { ref_count += 4 }
        }
        for row in 0u64..2u64 {
            let pair = (code >> (2*row)) & 3u64
            if pair == 1 || pair == 2 { simple += 4 }
        }
        for _k in 0u64..lines {
            let y = ctx.len().to_f32()+2.0
            ctx.line(ui.canvas.Pt.new(1.0,y),ui.canvas.Pt.new(40.0,y),style)
        }
    }
    assert demand == 232 && ctx.len() == demand
    assert ref_count == 336 && simple == 288
    for i in 0u64..32u64 {
        let y = 260.0+i.to_f32()
        ctx.line(ui.canvas.Pt.new(1.0,y),ui.canvas.Pt.new(40.0,y),style)
    }
    assert ctx.len() == 256 && demand+32 == 264
}
```

</details>
