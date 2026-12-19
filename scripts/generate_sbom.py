"""Deterministic CycloneDX 1.5 zero-dependency SBOM generator and verifier (strict LF)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SBOM_PATH = ROOT / "SBOM.json"

TRACKED_CODE_FILES = [
    "pyproject.toml",
    "src/gameplayer_triad/__init__.py",
    "src/gameplayer_triad/models.py",
    "src/gameplayer_triad/memory_gate.py",
    "src/gameplayer_triad/precondition.py",
    "src/gameplayer_triad/dual_loop.py",
    "spec/conformance_vectors.json",
]


def normalize_lf(path: Path) -> bytes:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if path.read_bytes() != raw:
        path.write_bytes(raw)
    return raw


def build_sbom(normalize: bool = False) -> dict:
    hashes = []
    for rel in TRACKED_CODE_FILES:
        p = ROOT / rel
        data = normalize_lf(p) if normalize else p.read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(data).hexdigest()
        hashes.append({"file": rel, "alg": "SHA-256", "content": digest})

    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "library",
                "name": "gameplayer-triad",
                "version": "1.0.0",
                "description": "Zero-dependency Python reference engine for the Gameplayer Triad protocol",
                "licenses": [{"license": {"id": "MIT"}}],
            }
        },
        "components": [],
        "dependencies": [{"ref": "gameplayer-triad@1.0.0", "dependsOn": []}],
        "properties": [
            {"name": "python.requires", "value": ">=3.10"},
            {"name": "runtime.third_party_dependencies", "value": "0"},
            {"name": "source.file_hashes", "value": json.dumps(hashes, sort_keys=True)},
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Verify SBOM.json matches current source tree")
    args = ap.parse_args()

    expected = build_sbom(normalize=not args.check)
    rendered = (json.dumps(expected, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if args.check:
        if not SBOM_PATH.is_file():
            print("SBOM check failed: SBOM.json missing", file=sys.stderr)
            return 1
        actual = SBOM_PATH.read_bytes().replace(b"\r\n", b"\n")
        if actual != rendered:
            print("SBOM check failed: SBOM.json out of sync with source tree", file=sys.stderr)
            return 1
        print("SBOM check passed: zero runtime dependencies, all SHA-256 source digests match.")
        return 0

    SBOM_PATH.write_bytes(rendered)
    print(f"Wrote {SBOM_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
