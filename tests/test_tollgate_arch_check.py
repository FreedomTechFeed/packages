#!/usr/bin/env python3
"""Tests for scripts/tollgate-arch-check.py.

Each test encodes a mistake that produced a wrong answer in practice:
  * a naive DEPENDS parse reporting +GO_ARCH_DEPENDS as a missing package;
  * a continuation line dropped, hiding half the dependency closure;
  * the apk/ipk/bundle filename conventions mixed up, 404ing a correct URL;
  * an arch regex without dashes silently dropping every validated row;
  * a flash check that only knows the default payload and so calls a 16 MB
    device impossible when the upx variant fits.
"""
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "archcheck", ROOT / "scripts" / "tollgate-arch-check.py"
)
archcheck = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archcheck)


def test_depends_ignores_build_time_arch_helper():
    assert archcheck.parse_depends("DEPENDS:=+nodogsplash +jq $(GO_ARCH_DEPENDS)\n") == [
        "nodogsplash",
        "jq",
    ]


def test_depends_joins_continuation_lines():
    mk = (
        "  DEPENDS:=+libpthread +libmicrohttpd-no-ssl +iptables-nft \\\n"
        "        +kmod-loop +e2fsprogs\n"
    )
    assert archcheck.parse_depends(mk) == [
        "libpthread",
        "libmicrohttpd-no-ssl",
        "iptables-nft",
        "kmod-loop",
        "e2fsprogs",
    ]


def test_depends_strips_version_constraints_and_dedupes():
    assert archcheck.parse_depends("DEPENDS:=+foo>=1.2 +bar +foo +baz/qux\n") == [
        "foo",
        "bar",
        "baz",
    ]


def test_apk_and_ipk_use_underscore_before_arch():
    assert (
        archcheck.asset_name("0.6.0_rc6", "mipsel_24kc", "ramips-mt7621", "apk")
        == "tollgate-wrt_0.6.0_rc6_mipsel_24kc-ramips-mt7621.apk"
    )
    assert (
        archcheck.asset_name("0.6.0_rc6", "mipsel_24kc", "ramips-mt7621", "ipk")
        == "tollgate-wrt_0.6.0_rc6_mipsel_24kc-ramips-mt7621.ipk"
    )


def test_offline_bundle_uses_dash_after_name():
    assert (
        archcheck.asset_name("0.6.0_rc6", "mipsel_24kc", "ramips-mt7621", "bundle")
        == "tollgate-wrt-0.6.0_rc6_mipsel_24kc-ramips-mt7621-offline.tar.gz"
    )


def test_find_asset_absent_returns_none():
    names = ["tollgate-wrt_0.6.0_rc6_x86_64-x86-64.apk"]
    assert (
        archcheck.find_asset(names, "0.6.0_rc6", "mipsel_24kc", "ramips-mt7621", "apk")
        is None
    )


def test_find_asset_present_returns_name():
    want = "tollgate-wrt_0.6.0_rc6_mipsel_24kc-ramips-mt7621.apk"
    assert (
        archcheck.find_asset([want], "0.6.0_rc6", "mipsel_24kc", "ramips-mt7621", "apk")
        == want
    )


SAMPLE_TARGETS = """
| arch | target | example device | validated by | date | RC | notes |
|------|--------|----------------|--------------|------|----|-------|
| `mipsel_24kc` | `ramips-mt7621` | MT7621 routers | — | — | rc6 | x |
| `aarch64_cortex-a53` | `mediatek-filogic` | GL-MT3000 | c03rad0r | 2026-10-15 | rc6 | y |
"""


def test_rows_parse_and_validation_flag():
    rows = archcheck.arch_target_rows(SAMPLE_TARGETS)
    pairs = {(r["arch"], r["target"]): r["validated"] for r in rows}
    assert pairs[("mipsel_24kc", "ramips-mt7621")] is False
    assert pairs[("aarch64_cortex-a53", "mediatek-filogic")] is True


def test_dashed_arch_names_are_not_dropped():
    # aarch64_cortex-a53 contains a dash; an underscore-only regex silently
    # drops it and the validated table renders empty.
    rows = archcheck.arch_target_rows(SAMPLE_TARGETS)
    assert any(r["arch"] == "aarch64_cortex-a53" for r in rows)


def test_row_absent_is_not_supported():
    rows = archcheck.arch_target_rows(SAMPLE_TARGETS)
    assert not any(
        r["arch"] == "mips_24kc" and r["target"] == "ath79-generic" for r in rows
    )


def test_default_payload_does_not_fit_16mb_device():
    # The measured Cudy WR3000 v1 case: ~4.6 MB free, 21 MB payload.
    assert archcheck.fits(4.6, "default") is False


def test_upx_full_variant_does_NOT_fit_4_6mib():
    # 5.34 MiB > 4.6 MiB. The Cudy run only fit because the CLI was dropped;
    # claiming otherwise would fail on the device.
    assert archcheck.fits(4.6, "upx") is False


def test_upx_without_cli_fits_16mb_device():
    # 3.56 MiB — the variant the real WR3000 v1 installed.
    assert archcheck.fits(4.6, "upx-no-cli") is True


def test_large_overlay_fits_default():
    assert archcheck.fits(64.0, "default") is True


if __name__ == "__main__":
    import pytest

    sys.exit(pytest.main([__file__, "-v"]))
