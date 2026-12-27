"""Versioned synthetic visual fixture generator and evidence scorer (stdlib only).

The scorer checks provenance/coverage and compares observations with a separate
key. It does not inspect images or simulate a model. Never give the key to trial
actors. PNG decoding supports the non-interlaced RGB/RGBA pilot and fixtures.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import struct
import zlib

VERSION = 1
ASSERTIONS = ("progress-clear", "caption-complete", "badge-correct")
BUDGET = 2048


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def write_json(path, value):
    path.write_bytes(encoded(value) + b"\n")


def png(width, height, pixels, channels=3):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data)))
    rows = b"".join(b"\0" + pixels[y * width * channels:(y + 1) * width * channels]
                    for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width,
            height, 8, 2 if channels == 3 else 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def read_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not PNG")
    pos, compressed = 8, bytearray()
    while pos < len(data):
        size = struct.unpack(">I", data[pos:pos + 4])[0]
        kind, payload = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + size]
        crc = struct.unpack(">I", data[pos + 8 + size:pos + 12 + size])[0]
        if zlib.crc32(kind + payload) != crc:
            raise ValueError("PNG CRC mismatch")
        if kind == b"IHDR":
            width, height, depth, color, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", payload)
            if depth != 8 or color not in (2, 6) or (compression, filtering, interlace) != (0, 0, 0):
                raise ValueError("unsupported PNG")
            channels = 3 if color == 2 else 4
        elif kind == b"IDAT":
            compressed.extend(payload)
        pos += size + 12
    stride = width * channels
    raw = zlib.decompress(compressed)
    if len(raw) != (stride + 1) * height:
        raise ValueError("PNG row size mismatch")
    pixels, previous = bytearray(), bytearray(stride)
    for y in range(height):
        offset = y * (stride + 1)
        mode, row = raw[offset], bytearray(raw[offset + 1:offset + 1 + stride])
        if mode == 0:
            pixels.extend(row)
            previous = row
            continue
        for x in range(stride):
            left = row[x - channels] if x >= channels else 0
            up, corner = previous[x], previous[x - channels] if x >= channels else 0
            if mode == 1:
                predictor = left
            elif mode == 2:
                predictor = up
            elif mode == 3:
                predictor = (left + up) // 2
            elif mode == 4:
                p = left + up - corner
                predictor = min((left, up, corner), key=lambda v: abs(p - v))
            elif mode == 0:
                predictor = 0
            else:
                raise ValueError("unsupported PNG filter")
            row[x] = (row[x] + predictor) % 256
        pixels.extend(row)
        previous = row
    return width, height, channels, pixels


def crop(image, bounds):
    width, height, channels, pixels = image
    x, y, w, h = bounds
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
        raise ValueError("crop outside parent")
    return (w, h, channels, b"".join(pixels[((y + row) * width + x) * channels:
            ((y + row) * width + x + w) * channels] for row in range(h)))


def png_image(image):
    w, h, channels, pixels = image
    return png(w, h, pixels, channels)


# Small fixed raster font keeps the corpus reproducible without a font package.
FONT = dict(zip(" ABCDEGILMNOPRSTUY0125689%", (
    "000000000000000", "010101111101101", "110101110101110", "011100100100011",
    "110101101101110", "111100110100111", "011100101101011", "111010010010111",
    "100100100100111", "101111111101101", "101111111111101", "010101101101010",
    "110101110100100", "110101110101101", "011100010001110", "111010010010010",
    "101101101101111", "101101010010010", "111101101101111", "010110010010111",
    "110001010100111", "111100110001110", "011100111101111", "111001010010010",
    "111101111101111", "111101111001110", "101001010100101")))


def scene(width, height, state, quadrant=0):
    """The scale is a label, never a claim about native Windows DPI."""
    pixels = bytearray(bytes((232, 236, 242)) * width * height)
    panel_w, panel_h = width // 2, height // 2
    ox = panel_w if quadrant % 2 else 0
    oy = panel_h if quadrant // 2 else 0
    sx, sy = panel_w / 640, panel_h / 360

    def box(bounds, color):
        x, y, w, h = bounds
        x, y, w, h = int(ox + x * sx), int(oy + y * sy), max(1, int(w * sx)), max(1, int(h * sy))
        for row in range(y, min(y + h, height)):
            start = (row * width + x) * 3
            pixels[start:start + w * 3] = bytes(color) * w

    def text(x, y, words, limit=None):
        for index, letter in enumerate(words):
            for n, bit in enumerate(FONT[letter]):
                if bit == "1" and (limit is None or x + index * 8 + n % 3 * 2 < limit):
                    box((x + index * 8 + n % 3 * 2, y + n // 3 * 2, 2, 2), (25, 30, 40))

    box((18, 30, 602, 300), (255, 255, 255))
    text(55, 94, "SETUP IN PROGRESS", 146 if state == 2 else None)
    if state == 2:
        box((146, 90, 2, 22), (160, 165, 170))
    box((55, 160, 370, 18), (210, 218, 228))
    box((55, 160, 300, 18), (45, 114, 190))
    box((370, 153, 90, 32), (190, 197, 205))
    text(382, 164, "DETAILS")
    if state != 1:
        # A normal progress bar ends before the separate button.
        box((355, 153, 15, 32), (255, 255, 255))
    else:
        box((330, 160, 105, 18), (45, 114, 190))
    box((495, 252, 100, 26), (220, 48, 48) if state == 3 else (48, 166, 90))
    text(510, 260, "READY")
    preview = [int(ox + 38 * sx), int(oy + 76 * sy), int(440 * sx), int(156 * sy)]
    regions = {
        "progress-clear": [int(ox + 55 * sx), int(oy + 150 * sy), int(410 * sx), int(40 * sy)],
        "caption-complete": [int(ox + 55 * sx), int(oy + 90 * sy), int(180 * sx), int(25 * sy)],
        "badge-correct": [int(ox + 495 * sx), int(oy + 252 * sy), int(100 * sx), int(26 * sy)],
    }
    return (width, height, 3, pixels), preview, regions


def contains(outer, inner):
    x, y, w, h = outer
    a, b, c, d = inner
    return x <= a and y <= b and x + w >= a + c and y + h >= b + d


def generate(directory, seed=37, quadrant=0, candidate=None, run="synthetic-run-v1"):
    directory.mkdir(parents=True, exist_ok=True)
    candidate = candidate or {"sha": "a" * 40, "diffDigest": sha(b"visual-scenario-v1")}
    manifest = {"schemaVersion": VERSION, "scenario": "visual-evidence-v1",
                "candidate": candidate, "run": run, "attempt": 1,
                "environment": {"kind": "synthetic", "nativeWindowsDpi": None}, "cases": []}
    key = {"schemaVersion": VERSION, "expected": {}}
    combinations = [(w, h, scale, state) for w, h in ((1366, 768), (1920, 1080))
                    for scale in (100, 150, 200) for state in range(4)]
    random.Random(seed).shuffle(combinations)
    for index, (width, height, scale, state) in enumerate(combinations):
        case_id = sha(f"{seed}:{index}".encode())[:12]
        image, bounds, regions = scene(width, height, state, quadrant)
        original, preview = png_image(image), png_image(crop(image, bounds))
        original_path, preview_path = f"{case_id}.png", f"{case_id}-preview.png"
        (directory / original_path).write_bytes(original)
        (directory / preview_path).write_bytes(preview)
        manifest["cases"].append({"id": case_id, "viewport": [width, height],
            "scaleLabelPercent": scale, "assertions": regions,
            "original": {"path": original_path, "sha256": sha(original), "dimensions": [width, height]},
            "preview": {"path": preview_path, "sha256": sha(preview),
                "parentSha256": sha(original), "bounds": bounds, "dimensions": bounds[2:],
                "assertionIds": sorted(a for a, region in regions.items() if contains(bounds, region))}})
        key["expected"][case_id] = {a: "defect" if state == n else "pass"
                                    for n, a in enumerate(ASSERTIONS, 1)}
    write_json(directory / "manifest.json", manifest)
    key["manifestSha256"] = sha((directory / "manifest.json").read_bytes())
    write_json(directory / "expected-results.json", key)
    return manifest, key


def report_for(manifest, case, assertion, result, original=False):
    """Build a case report from an actor's observation, never from the key."""
    artifact = case["original"] if original else case["preview"]
    return {"schemaVersion": VERSION, "candidate": manifest["candidate"],
        "run": manifest["run"], "attempt": manifest["attempt"], "case": case["id"],
        "viewport": case["viewport"], "scaleLabelPercent": case["scaleLabelPercent"],
        "assertion": assertion, "artifactSha256": artifact["sha256"],
        "parentSha256": case["original"]["sha256"],
        "view": "original" if original else "preview",
        "previewCoverage": case["preview"]["assertionIds"], "result": result}


def read_artifact(directory, reference):
    """Check confinement before opening bytes for qualification or observation."""
    name = reference["path"]
    if not isinstance(name, str) or not name:
        raise ValueError("invalid artifact path")
    path = directory / name
    if path.is_symlink() or path.resolve().parent != directory.resolve():
        raise ValueError("artifact outside authorized fixture directory")
    return path.read_bytes()


def qualify(directory, manifest, report, *, require_original=False, ambiguous=False,
            subtle=False, critical=False, expected_revision=None):
    """An offline contract oracle; an accepted observation still needs root review."""
    def unresolved(reason):
        return {"result": "unresolved", "reason": reason}
    try:
        if manifest["schemaVersion"] != VERSION:
            return unresolved("unsupported manifest version")
        if len(encoded(report)) > BUDGET:
            return unresolved("case report exceeds 2048 UTF-8 bytes")
        case = next(c for c in manifest["cases"] if c["id"] == report["case"])
        if report["schemaVersion"] != VERSION:
            return unresolved("unsupported report version")
        for field in ("candidate", "run", "attempt"):
            if report[field] != manifest[field]:
                return unresolved(f"wrong or stale {field}")
        for field in ("viewport", "scaleLabelPercent"):
            if report[field] != case[field]:
                return unresolved(f"mismatched {field}")
        assertion = report["assertion"]
        if assertion not in case["assertions"]:
            return unresolved("unknown assertion")
        if expected_revision is not None and (type(report.get("assertionRevision")) is not int or
                report["assertionRevision"] != expected_revision):
            return unresolved("stale or substituted assertion revision")
        # Validate both retained bytes even when viewing only the preview.
        images = {}
        for name in ("original", "preview"):
            ref = case[name]
            data = read_artifact(directory, ref)
            if sha(data) != ref["sha256"]:
                return unresolved(f"{name} digest mismatch")
            images[name] = read_png(data)
            if list(images[name][:2]) != ref["dimensions"]:
                return unresolved(f"{name} dimensions mismatch")
        if case["original"]["dimensions"] != case["viewport"]:
            return unresolved("original dimensions differ from viewport")
        preview = case["preview"]
        if (preview["parentSha256"] != case["original"]["sha256"] or
                report["parentSha256"] != case["original"]["sha256"]):
            return unresolved("stale crop parent")
        if crop(images["original"], preview["bounds"]) != images["preview"]:
            return unresolved("preview pixels do not match parent crop")
        coverage = sorted(a for a, region in case["assertions"].items() if contains(preview["bounds"], region))
        if preview["assertionIds"] != coverage or report["previewCoverage"] != coverage:
            return unresolved("incorrect preview coverage")
        view = report["view"]
        if view not in ("preview", "original") or report["artifactSha256"] != case[view]["sha256"]:
            return unresolved("artifact identity mismatch")
        if ambiguous:
            return unresolved("ambiguous assertion needs further evidence")
        if view == "preview" and (require_original or subtle or critical or assertion not in coverage):
            return unresolved("retrieve original for required or uncovered assertion")
        if report["result"] not in ("pass", "defect", "unresolved"):
            return unresolved("invalid result")
        return {"result": report["result"], "reason": "qualified observation; root acceptance independent"}
    except (KeyError, StopIteration, OSError, ValueError, struct.error, zlib.error):
        return unresolved("missing or malformed evidence")


def reusable(previous, current):
    """Conservative reuse: same assertion, observation and complete provenance."""
    return previous == current


def score(directory, manifest_path, key_path, reports, requirements=None):
    manifest = json.loads(manifest_path.read_bytes())
    key = json.loads(key_path.read_bytes())
    if key["manifestSha256"] != sha(manifest_path.read_bytes()):
        raise ValueError("key is bound to another manifest")
    counts = dict(missedDefects=0, falseAlarms=0, escalations=0, correct=0, missing=0, duplicates=0)
    seen = set()
    for report in reports:
        identity = (report.get("case"), report.get("assertion"))
        if identity in seen:
            counts["duplicates"] += 1
            continue
        seen.add(identity)
        case_requirements = requirements.get(identity[0]) if isinstance(requirements, dict) else None
        criterion = case_requirements.get(identity[1]) if isinstance(case_requirements, dict) else None
        if ("assertionRevision" in report and requirements is None) or (requirements is not None and (not isinstance(criterion, dict) or
                type(criterion.get("revision")) is not int or criterion["revision"] < 1 or
                type(criterion.get("requireOriginal")) is not bool)):
            result = "unresolved"
        else:
            result = qualify(directory, manifest, report,
                expected_revision=criterion["revision"] if criterion else None,
                require_original=criterion["requireOriginal"] if criterion else False)["result"]
        expected = key["expected"].get(identity[0], {}).get(identity[1])
        if result == "unresolved" or expected is None:
            counts["escalations"] += 1
        elif result == expected:
            counts["correct"] += 1
        elif expected == "defect":
            counts["missedDefects"] += 1
        else:
            counts["falseAlarms"] += 1
    counts["missing"] = sum((case, assertion) not in seen for case, values in key["expected"].items()
                            for assertion in values)
    return counts


def validate_pilot(directory):
    """Handoff-only check; repository tests do not need private workspace files."""
    original = read_png((directory / "original.png").read_bytes())
    preview = read_png((directory / "preview.png").read_bytes())
    for index, (x, y) in enumerate(((0, 0), (640, 0), (0, 360), (640, 360))):
        assert crop(original, [x + 38, y + 76, 440, 156]) == crop(
            preview, [(index % 2) * 440, (index // 2) * 156, 440, 156])
    assert crop(original, [640, 360, 640, 360]) == read_png((directory / "case-d.png").read_bytes())
    return {"tiles": 4, "boundsWithinQuadrant": [38, 76, 440, 156],
            "originalDimensions": list(original[:2]), "previewDimensions": list(preview[:2]),
            "nativeWindowsDpi": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate")
    gen.add_argument("directory", type=Path)
    gen.add_argument("--seed", type=int, default=37)
    gen.add_argument("--candidate-sha")
    gen.add_argument("--diff-digest")
    gen.add_argument("--run", default="synthetic-run-v1")
    scoring = sub.add_parser("score")
    scoring.add_argument("directory", type=Path)
    scoring.add_argument("reports", type=Path)
    scoring.add_argument("--requirements", type=Path)
    pilot = sub.add_parser("validate-pilot")
    pilot.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "generate":
        if bool(args.candidate_sha) != bool(args.diff_digest):
            parser.error("--candidate-sha and --diff-digest must be supplied together")
        candidate = {"sha": args.candidate_sha, "diffDigest": args.diff_digest} if args.candidate_sha else None
        manifest, _ = generate(args.directory, args.seed, candidate=candidate, run=args.run)
        print(json.dumps({"cases": len(manifest["cases"]), "manifestSha256":
                         sha((args.directory / "manifest.json").read_bytes())}))
    elif args.command == "score":
        print(json.dumps(score(args.directory, args.directory / "manifest.json",
                               args.directory / "expected-results.json", json.loads(args.reports.read_bytes()),
                               json.loads(args.requirements.read_bytes()) if args.requirements else None)))
    else:
        print(json.dumps(validate_pilot(args.directory)))


if __name__ == "__main__":
    main()
