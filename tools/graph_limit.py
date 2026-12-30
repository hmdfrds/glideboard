"""Inspect a full Glide 1 graph, then spend one more item without growing the file."""

from hashlib import sha256
import json
import subprocess


def _span(actual, source, line_start, line, column, token):
    start = line_start + column - 1
    end = start + len(token)
    assert actual == dict(start=start, end=end, line=line, column=column), (line, column, actual)
    assert all(type(value) is int for value in actual.values())
    assert source[start:end] == token


def check_limit(program, folder):
    def inspect(data, status):
        p = subprocess.run([program, "inspect", "-"], cwd=folder, input=data, capture_output=True, timeout=30)
        assert not list(folder.iterdir()), "Unexpected file from graph inspection"
        assert p.returncode == status, (p.returncode, p.stderr[:200])
        raw, other = (p.stderr, p.stdout) if status else (p.stdout, p.stderr)
        assert not other, other[:200]
        result = json.loads(raw.decode("utf-8"))
        assert result["schema"] == "glide/1" and result["ok"] is (status == 0)
        return result, raw

    # One panel and one node leave 1,022 links. Pad before them to reach both source limits.
    name = b"A" * 64
    row = name + b" -> " + name
    prefix = b"glide 1\n#" + b"x" * 123137 + b"\n" * 3073
    body = b"\n".join([row] * 1022)
    source = prefix + body
    assert len(source) == 262144 and source.count(b"\n") + 1 == 4096

    report, raw = inspect(source, 0)
    assert raw.endswith(b"}\n") and raw.count(b"\n") == 1
    assert report["scene"] == "base" and report["scenes"] == ["base"] and report["bindings"] == []
    panel, = report["panels"]
    node, = panel["nodes"]
    assert panel["kind"] == "chain" and node["path"] == [name.decode("ascii")]
    _span(panel["span"], source, len(prefix), 3075, 1, body)
    _span(node["span"], source, len(prefix), 3075, 1, name)
    assert len(panel["edges"]) == 1022
    for i, edge in enumerate(panel["edges"]):
        start = len(prefix) + i * (len(row) + 1)
        assert edge["from"] == edge["to"] == node["path"]
        _span(edge["from_span"], source, start, 3075 + i, 1, name)
        _span(edge["arrow_span"], source, start, 3075 + i, 66, b"->")
        _span(edge["to_span"], source, start, 3075 + i, 69, name)

    # Attribute the added bytes on this ASCII fixture by removing just the three ranges.
    def compact():
        return len(json.dumps(report, separators=(",", ":")).encode()) + 1

    assert compact() == len(raw)
    for edge in panel["edges"]:
        for key in ("from_span", "arrow_span", "to_span"):
            del edge[key]
    pairs_only = compact()

    # The last target now introduces a second node, leaving no room for the final link.
    changed = source[:-1] + b"B"
    refusal, _ = inspect(changed, 1)
    error, = refusal["diagnostics"]
    assert error["code"] == "limit_items"
    _span(error["span"], changed, len(changed) - len(row), 4096, 69, name[:-1] + b"B")
    print(f"Graph limit source_bytes={len(source)} edges={len(panel['edges'])} "
          f"json_bytes_with_lf={len(raw)} pairs_only={pairs_only} sha256={sha256(raw).hexdigest()} "
          "refusal=limit_items@4096:69 stdout_bytes=0")
