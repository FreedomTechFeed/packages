# Capacity and readiness per (arch, target) — the checks a row does not cover

`TARGETS.md` answers "is there a build for this pair". It does not answer
"will it install **here**". Three things decide that, and from a router shell
all three failures look the same: the install just refuses.

1. **An asset published for the pair** — `.apk` for 25.12+, `.ipk` for 24.10.
2. **The dependency closure resolvable** from the device's own index.
3. **Enough free overlay** to land the payload.

`scripts/tollgate-arch-check.py` answers all three offline, from this repo,
without touching a device:

```sh
python3 scripts/tollgate-arch-check.py --arch mipsel_24kc --target ramips-mt7621 \
    --version 0.6.0_rc6 --free-mb 7.47
```

```
mipsel_24kc / ramips-mt7621 @ 0.6.0_rc6
  row in TARGETS.md  : yes
  hardware validated : no
  depends (7)      : nodogsplash jq ca-bundle kmod-loop kmod-fs-ext4 e2fsprogs losetup
  apk                : tollgate-wrt_0.6.0_rc6_mipsel_24kc-ramips-mt7621.apk
  free overlay       : 7.47 MiB
  fits default (20.03 MiB) : NO
  fits upx (5.34 MiB)      : yes
  fits upx without CLI (3.56 MiB) : yes
```

---

## Payload sizes are the constraint, not the arch

The arch is almost never the problem — the feed builds every row in
`release-assets.py` `RELEASES` for both package managers. **Flash is the
problem**, and it is device-specific rather than target-specific, so a
`TARGETS.md` row cannot express it.

| Variant | Size (MiB) | What it omits |
|---|---|---|
| default | **20.03** | nothing |
| `upx-ultra-brute` | **5.34** | nothing |
| `upx-ultra-brute`, CLI dropped | **3.56** | `/usr/bin/tollgate` (droppable after provisioning) |

Measured on the v0.6.0-rc6 release: `/usr/bin/tollgate-wrt` 12,361,280 B +
`/usr/bin/tollgate` 7,373,632 B ≈ 20.03 MiB uncompressed, 8.5 MB compressed.

### Units matter — `5.34 MiB` does not fit in `4.6 MB` free unless you say what changed

The Cudy WR3000 v1 case is documented as "~4.6 MB free" and "a 5.34 MiB
payload installed". Read literally those contradict. The reconciliation is in
that same paragraph and is easy to skim past: the **1.78 MiB `tollgate` CLI was
dropped**, taking it to 3.56 MiB.

The tool models this as three distinct variants for exactly that reason.
Reporting "upx fits" for a 4.6 MiB overlay without the CLI caveat is a claim
that fails on the device.

### Known capacity cases

| Device | Free overlay | Default fits | upx fits | upx w/o CLI | Source |
|---|---|---|---|---|---|
| Cudy WR3000 v1 (16 MB SPI-NOR) | ~4.6 MiB | no | no | **yes** | measured, `per-arch-release-assets.md` |
| COMFAST CF-WR632AX (128 MiB NAND) | ample | yes | — | — | documented, not measured |
| Zyxel NR7101 (ramips-mt7621, ubifs) | **7.47 MiB** | no | **yes** | yes | measured on the unit, 2026-12-09 |

The NR7101 row is the reason this document exists: it is a `ramips-mt7621`
device whose overlay is far smaller than the 128 MiB-NAND assumption a reader
might carry over from COMFAST, but large enough that the upx variant fits
**with** the CLI. Whether it runs is untested — see the honesty note below.

---

## The dependency closure is real and resolves

`net/tollgate-wrt/Makefile` declares:

```
DEPENDS:=+nodogsplash +jq +ca-bundle +kmod-loop +kmod-fs-ext4 +e2fsprogs +losetup
```

All seven resolve on OpenWrt 25.12.4 / `mipsel_24kc` from the official index:

```
nodogsplash-5.0.2-r2   jq-1.8.1-r2   ca-bundle-20260816-r2
kmod-loop-6.12.87-r1   kmod-fs-ext4-6.12.87-r1
e2fsprogs-1.47.3-r1    losetup-2.41.5-r1
```

Two of these are not incidental. `kmod-loop` + `kmod-fs-ext4` + `e2fsprogs` +
`losetup` exist because `wallet.db` is a bbolt file mapped with a **shared
mmap**, which jffs2 cannot serve (`EINVAL`). On an ubifs/ext4/f2fs overlay they
are unused weight; on a jffs2 device they are the documented loopback-ext4
workaround. A reader on `ramips-mt7621` (a jffs2-prone target family) should
check which case they are in **before** installing, because the failure without
them is misreported as `no reachable mints`.

---

## Honesty note — what is NOT measured

- **No `ramips-mt7621` device has run `tollgate-wrt`.** The `TARGETS.md` row is
  `—` for hardware validation and this document does not change that.
- The NR7101 free-overlay figure is measured; its **install** is not.
- `upx-ultra-brute` artifacts are built by the **module** repo's CI for
  `aarch64_cortex-a53` only. There is no published `upx` variant for
  `mipsel_24kc`, so a 7.47 MiB-overlay `ramips-mt7621` device has no published
  package that fits today — that is the open gap, and stating it is the point of
  this section.
