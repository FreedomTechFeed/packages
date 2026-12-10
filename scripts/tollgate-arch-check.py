#!/usr/bin/env python3
"""tollgate-arch-check.py — can this feed actually ship to a given (arch, target)?

Answers the question a device owner actually asks: "is there a published asset
for MY router, and does its dependency closure exist for MY OpenWrt release?"

Why this exists
    TARGETS.md carries a row per (arch, target) and says a row covers every
    device in that target. That is true for the BUILD. It is not the same
    question as "will it install here", which also needs:
      * an asset published for that pair (apk for 25.12+, ipk for 24.10),
      * the recipe's DEPENDS resolvable from the device's own index,
      * enough free overlay to land the payload.

    Those three failures look identical from a router shell — the install just
    refuses — and the difference decides whether the answer is "add a row",
    "add an index" or "this device cannot fit it".

    The flash case is not hypothetical: the default payload is 21 MB
    uncompressed and a 16 MB SPI-NOR device has ~4.6 MB free, which is why the
    upx-ultra-brute variant exists (5.34 MiB, measured on a Cudy WR3000 v1).

Read-only. Reads local files; contacts nothing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

# DEPENDS tokens that are never packages: build-time architecture helpers.
# Counting them as unresolved is the classic false alarm.
NON_PACKAGE_TOKENS = {"GO_ARCH_DEPENDS", "PKGARCH"}

TARGETS_DOC = "TARGETS.md"

# Measured on the v0.6.0-rc6 release; stated so a caller can compare.
# Units are MiB throughout (1 MiB = 1.048576 MB) — mixing MiB and MB is how a
# "fits" verdict silently flips.
DEFAULT_PAYLOAD_MIB = 20.03      # 21 MB uncompressed as documented
UPX_FULL_MIB = 5.34              # tollgate-wrt + tollgate CLI + config/portal
UPX_NO_CLI_MIB = 3.56            # 5.34 - 1.78 (the CLI, droppable after provisioning)


def parse_depends(makefile_text: str) -> list[str]:
    """Return the package names in a recipe's DEPENDS line(s).

    Continuation lines (trailing backslash) are joined FIRST — otherwise half
    the dependency closure is silently invisible, which is how a "closure
    resolves" claim gets made about a third of the real set.
    """
    joined = re.sub(r"\\\s*\n\s*", " ", makefile_text)
    deps: list[str] = []
    for line in joined.splitlines():
        m = re.search(r"^\s*DEPENDS\s*:?=\s*(.+)$", line)
        if not m:
            continue
        for tok in m.group(1).split():
            if tok.startswith("$(") or tok in NON_PACKAGE_TOKENS:
                continue
            name = tok.lstrip("+")
            name = re.split(r"[<>=/]", name)[0]
            if name:
                deps.append(name)
    seen: set[str] = set()
    out: list[str] = []
    for d in deps:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out


def arch_target_rows(targets_md: str) -> list[dict]:
    """Parse the TARGETS.md table into rows of {arch, target, validated}."""
    rows: list[dict] = []
    for line in targets_md.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 6:
            continue
        arch, target = cells[0].strip("`"), cells[1].strip("`")
        # Real arch names contain DASHES (aarch64_cortex-a53,
        # arm_cortex-a7_neon-vfpv4, x86_64). Excluding them silently dropped
        # every validated row and made the table look empty.
        if not re.match(r"^[a-z0-9][a-z0-9_.-]*$", arch):
            continue
        validated = cells[3].strip()
        rows.append({"arch": arch, "target": target, "validated": validated != "—"})
    return rows


def asset_name(version: str, arch: str, target: str, kind: str) -> str:
    """Build the published asset name for a pair.

    Two conventions exist and mixing them 404s a URL that looks correct:
      apk/ipk : tollgate-wrt_<ver>_<arch>-<target>.{apk,ipk}      (underscore)
      bundle  : tollgate-wrt-<ver>_<arch>-<target>-offline.tar.gz (dash)
    """
    if kind == "bundle":
        return f"tollgate-wrt-{version}_{arch}-{target}-offline.tar.gz"
    return f"tollgate-wrt_{version}_{arch}-{target}.{kind}"


def find_asset(names: list[str], version: str, arch: str, target: str, kind: str) -> str | None:
    want = asset_name(version, arch, target, kind)
    return want if want in names else None


def fits(free_mib: float, variant: str = "default") -> bool:
    """Does a payload variant fit in `free_mib`?

    Three variants, because the measured Cudy WR3000 v1 case only fits with the
    CLI dropped — and calling 5.34 MiB "fits in 4.6 MB" without that detail is
    the kind of claim that fails on the device.
    """
    need = {
        "default": DEFAULT_PAYLOAD_MIB,
        "upx": UPX_FULL_MIB,
        "upx-no-cli": UPX_NO_CLI_MIB,
    }[variant]
    return free_mib >= need


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--version", default="0.6.0_rc6")
    ap.add_argument("--free-mb", type=float, default=None,
                    help="free overlay in MB, to check the payload fits")
    ap.add_argument("--recipe", default="net/tollgate-wrt/Makefile")
    ap.add_argument("--targets", default=TARGETS_DOC)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    try:
        recipe = open(args.recipe, encoding="utf-8").read()
        targets_md = open(args.targets, encoding="utf-8").read()
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 4

    deps = parse_depends(recipe)
    rows = arch_target_rows(targets_md)
    row = next((r for r in rows if r["arch"] == args.arch and r["target"] == args.target), None)

    verdict = {
        "arch": args.arch,
        "target": args.target,
        "version": args.version,
        "row_present": row is not None,
        "hardware_validated": bool(row and row["validated"]),
        "depends": deps,
        "assets": {
            k: asset_name(args.version, args.arch, args.target, k)
            for k in ("apk", "ipk", "bundle")
        },
    }
    if args.free_mb is not None:
        verdict["free_mib"] = args.free_mb
        verdict["fits_default"] = fits(args.free_mb, "default")
        verdict["fits_upx"] = fits(args.free_mb, "upx")
        verdict["fits_upx_no_cli"] = fits(args.free_mb, "upx-no-cli")

    if args.json:
        print(json.dumps(verdict, indent=1))
    else:
        print(f"{args.arch} / {args.target} @ {args.version}")
        print(f"  row in TARGETS.md  : {'yes' if row else 'NO — not a published target'}")
        print(f"  hardware validated : {'yes' if verdict['hardware_validated'] else 'no'}")
        print(f"  depends ({len(deps)})      : {' '.join(deps)}")
        print(f"  apk                : {verdict['assets']['apk']}")
        if args.free_mb is not None:
            print(f"  free overlay       : {args.free_mb} MiB")
            print(f"  fits default ({DEFAULT_PAYLOAD_MIB} MiB) : "
                  f"{'yes' if verdict['fits_default'] else 'NO'}")
            print(f"  fits upx ({UPX_FULL_MIB} MiB)      : "
                  f"{'yes' if verdict['fits_upx'] else 'NO'}")
            print(f"  fits upx without CLI ({UPX_NO_CLI_MIB} MiB) : "
                  f"{'yes' if verdict['fits_upx_no_cli'] else 'NO'}")

    return 0 if row else 1


if __name__ == "__main__":
    sys.exit(main())
