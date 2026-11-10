# SPDX-License-Identifier: GPL-3.0-only
#
# tollgate-wrt — Cashu-powered WiFi payment gateway for OpenWrt.
#
# Directory holding this recipe, captured BEFORE any include so
# $(MAKEFILE_LIST)'s last word is still this file (rules.mk/package.mk append
# many paths, e.g. the toolchain dir). Used to install the portal/admin
# assets staged into files/ by scripts/build-portal-bundle.sh (build-in-CI) —
# see the install recipe and files/ note below.
PKG_MAKEFILE_DIR:=$(dir $(abspath $(lastword $(MAKEFILE_LIST))))
#
# This feed package downloads the upstream source tarball and builds it with
# golang-package.mk. The upstream repo (tollgate-module-basic-go) is NOT
# modified — its Go source lives under src/ and uses a multi-module layout
# (the main module at src/ plus sibling sub-modules wired via `replace`).
#
# The runtime files (init.d, uci-defaults, nftables.d, hotplug.d, man pages,
# usr/bin helpers, keep.d) are NOT vendored into this feed. They are installed
# directly from the SOURCE TARBALL's packaging/files/ directory (see
# $(PKG_TARBALL_DIR) below), which ships OpenWrt-shaped files because upstream
# releases its own .ipk from the same tree. Bumping PKG_SOURCE_VERSION pulls in
# the matching runtime files automatically.
#
# The captive-portal + admin SPAs are built IN CI (build-in-CI rule, #335): a
# workflow step runs net/tollgate-wrt/scripts/build-portal-bundle.sh, which
# clones OpenTollGate/tollgate-captive-portal-site at the immutable commit
# pinned in vendor.lock.json, runs `npm run build`, and stages the result under
# files/tollgate-captive-portal-site/ and files/tollgate-admin/. The
# gh-action-sdk build mounts the workspace as /feed, so the install recipe below
# sees those staged files and ships them. No built asset is committed to this
# repo. See docs/architecture/portal-bundle-ownership.md for the placement map
# and net/tollgate-wrt/test-devendored.sh for the guard.
#
# Versioning: PKG_VERSION (apk-legal, underscore) names the package version
# while PKG_SOURCE_VERSION (the immutable upstream COMMIT SHA) drives the
# download URL/tarball name and the SHA-named build dirs below — see the
# version block for why they are split.
#
# One package, two binaries:
#   - tollgate-wrt : the service, the module-root main package at src/main.go
#   - tollgate      : the CLI, a SEPARATE module at src/cmd/tollgate-cli/
#
# Because the CLI is its own Go module it cannot share the main module's
# golang-package.mk build context, so Build/Compile builds the service via the
# default helper and then builds the CLI manually from its own module dir,
# reusing the framework's exported cross-compile/toolchain environment.

include $(TOPDIR)/rules.mk

PKG_NAME:=tollgate-wrt
# PKG_VERSION is the apk-legal package version. Since OpenWrt SDKs moved to
# apk (CONFIG_USE_APK, v24.10+), include/package-pack.mk feeds
# "version:$(VERSION)" = "$(PKG_VERSION)-r$(PKG_RELEASE)" to `apk mkpkg`, and
# apk-tools 3.x REJECTS hyphens ("package version is invalid", make Error 99).
# apk pre-release convention uses '_' (or '~'): 0.6.0_alpha2_pre2-r1 is accepted.
#
# '_pre' + counter marks this as a PRE-TAG build of the v0.6.0-alpha2 tree: it
# is the tip of main, built before the tag was cut. The counter distinguishes
# successive main-tip builds of the SAME pre-tag tree: the previous pin
# (089e876) shipped '_pre', this repin of a newer main tip (7cd1882) ships
# '_pre2'. apk orders it strictly ABOVE the build it replaces and strictly
# BELOW the eventual tag build —
#     0.6.0_alpha2_pre < 0.6.0_alpha2_pre2 < 0.6.0_alpha2
# — checked with `apk version -t` (ordering) and `apk version -c` (legality)
# on apk-tools 3.0.5, so a device already running '_pre' is OFFERED this build,
# and is then offered the real alpha2 once it is published. A tester can always
# tell from the installed version which of the three they are running.
# The counter MUST stay glued to the letters: '_pre.2' and '_pre_2' are both
# rejected by apk-tools 3 ("package version is invalid", `apk version -c`
# exit 1). The tag mirror stays derivable by the installer's rule (drop the
# leading 'v', turn '-' into '_'): v0.6.0-alpha2-pre2 -> 0.6.0_alpha2_pre2.
#
# pre4 published a package whose captive portal actually works (vendored
# assets); pre5 added the portal ENTRY cache-bust and the CLI main.version
# injection. pre6 repins to the module commit that carries the cache-bust
# UPSTREAM, so the feed-side 91-tollgate-portal-cachebust workaround is removed
# (one mechanism, not two). pre9 adds the postinst service restart for in-place
# upgrades and repins to the degraded-mode recovery pair (module #420/#421), so
# a mint outage under traffic no longer leaves a router stuck degraded. The
# release-publish workflow names assets by PKG_VERSION, so each change rides a
# NEW version. pre10 hardened 92-tollgate-admin-setup, but its second commit
# (a7ccc509) re-vendored the script back to the pre9 version — pre11 re-vendors
# it from portal-site main (#44, a260172): the board is served over HTTP on
# :8090 (the URL people type; HTTPS-only :8090 made http://<router>:8090/ dead
# on the MT3000), with an OPT-IN HTTPS listener on :8443 when a cert/key pair
# exists — one uhttpd instance cannot serve HTTP and HTTPS on the same port. It
# keeps the brand-deterministic webroot (__ADMIN_HOME__), LuCI-proofing (delete
# cgi/lua_prefix), :8090/:8443 exclusivity, and de-skin. pre11 also repins the
# module (below) to #449 (netifd wireless-status Wi-Fi scan) + #458 (captive-LAN
# access to :8090/:8443). pre12 re-vendors 92 from portal-site main (#45,
# cdd5028) to re-assert the captive-LAN :8090/:8443 users_to_router allow on
# EVERY install: the module's 99-tollgate-setup only applies it on a full setup
# pass, which apk upgrades skip (upstream #459), so an upgrade could leave :8443
# unreachable. pre13 re-vendors the portal + admin bundles (portal-site main
# #47/#48 + #46) and the tollgate rpcd ACL (allowing /tmp/dhcp.leases read so the
# board Devices page works on OpenWrt 25.x), and adds a cert-guarded
# uhttpd.main.redirect_https so LuCI's http://:8080 stops warning about an
# insecure password field. Module pin/hash unchanged.
#
# pre15 repins the module (below) to 42496214 — the MERGED MODULE MAIN TIP, 5
# commits PAST the v0.6.0-alpha4 tag (the tag exists; no alpha4 *release* does)
# — replacing the 170b4bd pin, and moves the portal pin WITH it:
# vendor.lock.json -> portal_commit 51a1429, the revision THAT module commit
# declares in packaging/build-inputs.json (.portal.commit), which carries the
# CU110 captive-portal swap-fee pre-check fix. Module pin and vendored portal
# SOURCE therefore describe one release instead of two; the bundle itself is
# still built in CI from the lock (see below).
#
# pre16 advances the pin again (below) to 2796d96c — module main TIP (0 commits
# behind main; 20 commits past the v0.6.0-alpha4 tag), replacing the pre15
# 42496214 pin. Compared with 42496214 the module pin brings #574 (layered
# /ln-invoice backpressure: a mint 429 must not stop sales, and the flood must
# not reach the mint; supersedes #564), #576 (guest-SSID client isolation),
# #575 (a client that left the network is unbound; supersedes #567), #554 (gate
# the release on the happy-path suite), #558 (record the outcome of a Receive
# that outlived its deadline), #566 (the :8090 admin board is unreachable from
# the guest network), #565 (fail closed when the :8090 board has no root
# credentials), #559 (log hygiene also covers proof secrets), #553 (canonicalise
# the client-supplied mint URL), #548 (resolve the client from the socket,
# refuse the sentinel, stop logging spendable tokens) and the pre15-era
# #543/#544/#545/#542 (portal repin, happy-path suite, gate-close fail-open fix,
# lease-path seam). PKG_SOURCE_TAG is UNCHANGED (v0.6.0-alpha4): the repo-root
# VERSION file is still v0.6.0-alpha4 at 2796d96c, so the base did not move —
# only the commit inside it.
#
# pre17 fixes the install RECIPE, not the pins, and the audit is what decides
# that: the file the package was missing
# (packaging/files/etc/nftables.d/31-admin-board-not-guest-reachable.nft, added
# by module #566) is ALREADY in the pre16 tarball at 2796d96c, so no module
# change was required for pre17. Module pin, PKG_SOURCE_TAG, the portal lock and
# PKG_HASH were therefore all left UNCHANGED from pre16 — PKG_HASH is never
# recomputed without a pin move, and pre18 moves the hash WITH the pin (below). Through pre16 the recipe staged etc/nftables.d/ from an explicit
# two-filename list, so that third fragment shipped upstream and never reached
# the package: the published pre16 APK's /etc/nftables.d/ held only
# 20-nds-enforce.nft and 30-backend-firewall.nft (plus the nodogsplash
# 10-custom-filter-chains.nft and README), and :8090 answered HTTP 200 from a
# br-lan (guest) client on the bench MT3000 — the exact thing #566 was merged to
# prevent, with a green release-publish run saying nothing about it. The recipe
# now stages the WHOLE directory by glob (see the install recipe), and
# net/tollgate-wrt/test-pkg-tarball-parity.sh is the both-directions guard that
# compares the staged set against the tarball's own packaging/files/ tree, so a
# future fragment (or a vanished one) fails a test instead of silently shipping.
#
# pre18 does BOTH things the pre17 hardware acceptance demanded, and nothing
# else: it moves the pin and it fixes the install sequence.
#
# (1) The pin moves to 33186bb3 — module main TIP (0 commits behind main; 9
# commits past the cfbfff5a pin #29 merged, 2796d96c before it), and PKG_HASH is
# recomputed for it. The hash is not a chore bolted on: it IS the identity of
# what every gate below measures, and test-pkg-tarball-parity.sh Gate A fails a
# pin move whose hash was not recalibrated. Tarball sha256 at 33186bb3:
# 872892c066cdefd340b3d0f140ad4815e2375165e3130a0d4efbeb05a5568279 (codeload,
# PKG_SOURCE_URL below). Those 9 commits ARE the pre18 content: #588 (a guest is
# answered by the portal, never by LuCI — the new 32-luci-not-guest-reachable.nft
# plus setup_uhttpd_trusted_entry), #593 (provision the router's TLS identity at
# setup, and require a covering certificate for redirect_https), #595 (a
# forgotten client is a completed close — the nodogsplash socket-wedge fix), #589
# (bind and serve :2121 before any mint-dependent init), #591, #590, #585, #592,
# #577. Without this move the release tag would ship bytes from before all of
# them. PKG_SOURCE_TAG stays v0.6.0-alpha4 — the repo-root VERSION file at
# 33186bb3 is still v0.6.0-alpha4 (Gate B re-checks it) — and the lock stays the
# deliberate one-commit-ahead pin described below: the module's declared
# .portal.commit at 33186bb3 is STILL e6fe0e0e, unchanged from 2796d96c and from
# cfbfff5a.
#
# (1b) The pin move needs NO recipe re-sync, and that is a measured result, not
# an assumption. packaging/ changed in four of the nine commits and every change
# is of a kind the recipe already consumes structurally: the two files they ADD
# (etc/nftables.d/32-luci-not-guest-reachable.nft and man/man8/tollgate-ssl-covers.8)
# are staged by the wildcards in the install recipe (never a hand-kept list —
# the pre16 defect), the files they CHANGE (etc/init.d/tollgate-wrt,
# etc/uci-defaults/99-tollgate-setup and the two ssl man pages) are installed
# verbatim out of the tarball, and packaging/Makefile's Package/<name>/postinst
# body — the sequence Package/tollgate-wrt/postinst is a verbatim copy of — is
# byte-identical at both pins (sha256
# 1a2b9e62e4e91ce36b2640c23a7b9ce01e41c81164a4d3e5ed498a5e1f9cf5fc), so the copy
# stays a copy. test-pkg-tarball-parity.sh Gate I compares the two bodies at the
# pin on every run, so this claim is enforced rather than asserted. No new
# dependency either: the DEPENDS line is unchanged and the new 99-tollgate-setup
# reaches the TLS identity through `tollgate ssl` (the Go CLI), not openssl.
#
# (2) pre17's postinst ran the three uci-defaults scripts and restarted ONLY
# /etc/init.d/tollgate-wrt. Those scripts write config; on an install onto a
# RUNNING router the live firewall/dnsmasq/uhttpd/nodogsplash keep the state
# they loaded at their own start, so the package was installed while the box
# still enforced the previous configuration — measured on the bench MT3000 as
# the four operator symptoms (LuCI served on :8090, icon-colour.png against the
# wrong webroot, no captive-portal redirect chain, IPv6 RAs still advertised)
# that disappeared only after a manual `fw4 reload`. The module's own postinst
# at PKG_SOURCE_VERSION already ran the correct sequence; this feed's recipe was
# the only install path missing it (see the ported block in
# Package/tollgate-wrt/postinst below). No new design, no new dependency: the
# same commands, the same order.
#
# THE LOCK'S PORTAL PIN MOVES ONE COMMIT AHEAD OF THE MODULE'S DECLARED ONE, and
# that is deliberate, not an oversight. vendor.lock.json -> portal_commit
# 4c092e0 carries portal #62 (an empty root password is root administration —
# fail closed on the :8090 board): the rpcd plugin, the rpcd ACL,
# 92-tollgate-admin-setup and the built admin SPA. Those four are exactly the
# artifacts THIS FEED vendors/builds from the portal repo — the rpcd plugin/ACL
# and 92 are committed under files/ and the SPAs are built in CI from the lock —
# so the module-side half of that fix (#565's 99-tollgate-setup and #566's
# 31-admin-board-not-guest-reachable.nft, installed from the module tarball)
# would ship WITHOUT its portal half if the lock stayed where the module points.
# The module at 2796d96c still declares .portal.commit = e6fe0e0e (the commit
# pre15/this round's earlier draft pinned), i.e. the commit immediately BELOW
# 4c092e0 — the module repo must repin for its own tag build to agree. Stated as
# a known divergence so nobody "fixes" the lock back: for this pre-release the
# club artifact deliberately carries BOTH halves of the admin-credential fix.
#
# pre19 takes the pre19 version string and the PORTAL RE-VENDOR — nothing else.
# PKG_VERSION moves to 0.6.0_alpha4_pre19, and vendor.lock.json's portal_commit
# already points at 4158030, which IS portal main after #62/#64/#65 — #62
# fail-closed admin credential, #64 coverage-based LuCI redirect, #65 admin
# board :8443 identity + :8090 redirect; the vendored 92 is re-copied
# byte-exactly from that same commit on this branch.
#
# The MODULE PIN then moves in the follow-up commit this block originally
# promised, so pre19 now describes ONE release instead of two halves:
# PKG_SOURCE_VERSION goes to afc86b3f — the merged module main TIP — and
# PKG_HASH is recomputed for it in the same commit (see both blocks below).
# Holding the pin back was deliberate while the module-side fixes were still in
# flight: the first commit's package could then be built and accepted against
# the pre19 portal half over the pre18 module half, which the PR body states as
# a known consequence rather than hiding it. This commit closes that gap, so
# `0.6.0_alpha4_pre19` names exactly one set of bytes. The 'Vendor drift guard'
# and 'Module tarball parity guard' jobs stay green across the split because
# each half is compared against its own pin.
#
# Read `_pre16`/`_pre17`/`_pre18`/`_pre19` honestly: like pre15, the pin sits
# AFTER the v0.6.0-alpha4 tag, so this is a post-tag MAIN-TIP build of the alpha4
# line, not a build that precedes the tag. The ordering the scheme needs still
# holds, and is why the base moved at pre15 (the feed's tag base has always
# equalled the module VERSION at the pin):
#     0.6.0_alpha2_pre13 < 0.6.0_alpha4_pre15 < 0.6.0_alpha4_pre16 < 0.6.0_alpha4_pre17
#     < 0.6.0_alpha4_pre18 < 0.6.0_alpha4_pre19 < 0.6.0_alpha4
# checked with the apk-tools 3 oracle (`apk version -c` legality, `apk version -t`
# ordering) on openwrt/rootfs:x86_64-v25.12.4 — see the PR body for the output.
# Consequence, stated rather than hidden: a device already running a published
# `0.6.0_alpha4` build is NOT offered this package (only pre-train devices are),
# by construction — the version string sorts below the tag even though these
# bytes are newer than it.
#
# pre20 takes the pre20 version string and NOTHING ELSE. Every commit on
# master since the pre19 tag (1a516d6f) is bundle-builder / test-suite only
# (#36 keepalive seed, #37 dep-closure, #38 guard, #40 guard-robustness, #41
# nodogsplash config FILE, #42 COMFAST target docs), so the MODULE PIN and
# PKG_HASH are deliberately UNCHANGED from pre19 — the module package bytes
# are identical. The WAN-less bundle does move: OFFLINE_INSTALLER_REF is
# advanced to 4cf9074f, the PRTA main tip that carries #186 (the nodogsplash
# config FILE seeded before the keepalive section, upstream source of truth)
# and #187 (the WAN-less surface contract). That is a repository variable,
# not a file in this repo, so it does not appear in this diff — stated here so
# the bundle change is not invisible to a reader of the pin.
#
# Ordering still holds (the pre19 line, unchanged):
#     0.6.0_alpha2_pre13 < 0.6.0_alpha4_pre15 < ... < 0.6.0_alpha4_pre19
#     < 0.6.0_alpha4_pre20 < 0.6.0_alpha4_pre21 < 0.6.0_alpha4_pre22
#     < 0.6.0_alpha4_pre23 < 0.6.0_alpha4
#     < 0.6.0_alpha4_pre23 < 0.6.0_rc1_pre24 < 0.6.0_rc1
#     < 0.6.0_rc1_pre24 < 0.6.0_rc1_pre25 < 0.6.0_rc1
#     < 0.6.0_rc1_pre25 < 0.6.0_rc1_pre26 < 0.6.0_rc1
# PKG_SOURCE_TAG stays v0.6.0-alpha4: the module repo-root VERSION file at
# PKG_SOURCE_VERSION is unchanged, and a repin that does not move the pin
# must not move the tag either.
#
# pre21 moves the pin and does nothing else — but unlike pre20, which took a
# version string while the module had not moved, the module DID move this time,
# so PKG_SOURCE_VERSION and PKG_HASH move with it (PKG_HASH is never recomputed
# without a pin move, and is never left stale across one). The pin is now the
# merged module main TIP 74cd6f99, which carries the three PRs the release was
# waiting on:
#   #625  the physical wired LAN ports move off the captive bridge onto
#         br-private — a cabled client is an owner-class client with internet,
#         the admin board and LuCI, and no payment step. This is the #607 SPLIT
#         the operator approved for this release; the full role machinery
#         (`tollgate.lan_ports.role`, `br-mgmt`) stays in #607, unmerged.
#   #624  generate the admin password without `od` — OpenWrt 25.12.5 images
#         ship a stripped busybox with no `od`, so the generator produced an
#         empty string and no root password could be applied.
#   #611  align golang.org/x/time across the nested modules so the contract
#         gate passes.
# NOT in this pin, and therefore NOT released by pre21: #605 (device-code
# pairing) and #607 (the LAN-role machinery). They remain open.
# PKG_SOURCE_TAG is UNCHANGED (v0.6.0-alpha4): the repo-root VERSION file at
# 74cd6f99 is still v0.6.0-alpha4, re-verified by extracting the pinned
# tarball's own VERSION rather than from memory, and enforced on every run by
# test-pkg-tarball-parity.sh Gate B.
#
# pre22 moves the pin and does nothing else — the same shape as pre21 (the
# module moved, so PKG_SOURCE_VERSION and PKG_HASH move with it; PKG_HASH is
# never recomputed without a pin move, and is never left stale across one). The
# pin is now the merged module main TIP 8b9ba86e, ONE commit past pre21's
# 74cd6f99:
#   #638  the owner-network API exemption. 30-backend-firewall.nft dropped
#         :2121 for every interface except br-lan and lo, and the admin board
#         lives on br-private — so the :8090 config UI rendered and every data
#         call it then made (http://<router>:2121/) was dropped silently, with
#         nothing the user could act on. The exemption set becomes
#         { "br-lan", "br-private", "lo" } for both nfproto families. The FEED
#         ships this without a feed-side file change because the install recipe
#         stages the module's WHOLE etc/nftables.d/ directory by wildcard, so
#         the fragment rides the pin move.
# Nothing else moves: PKG_SOURCE_TAG stays v0.6.0-alpha4 (the repo-root VERSION
# file at 8b9ba86e is still v0.6.0-alpha4, re-verified by extracting the pinned
# tarball's own VERSION rather than from memory, and enforced on every run by
# Gate B), and the portal lock is untouched because #638 changes no portal file.
# Still NOT in this pin, and therefore still NOT released by pre22: #605
# (device-code pairing) and #607 (the LAN-role machinery) — the same two pre21
# named.
#
# pre23 moves the pin and does nothing else -- the same shape as pre22 and pre21
# (the module moved, so PKG_SOURCE_VERSION and PKG_HASH move with it; PKG_HASH is
# never recomputed without a pin move, and is never left stale across one), and
# it changes no feed-side file other than this one. The pin is now the merged
# module main TIP cec22228, FOUR commits past pre22's 8b9ba86e:
#   #604  the private SSID's credentials and the administration-path scope become
#         operator settings: the setup writer reads them from config instead of
#         deriving them, so an operator's private-SSID key and the scope of the
#         administration path are theirs to set rather than regenerated.
#   #612  TLS ordering and install identity: the derived hop lands before the
#         reload, the operator's identity survives an install, and the postinst
#         runs the boot order the module expects.
#   #573  the session meter survives a MAC rotation -- session tickets are
#         issued/verified/rebound, so a client whose MAC changes keeps the access
#         it already paid for instead of silently losing the session.
#   #649  the legacy re-brand :8090 writer is DELETED. 99-tollgate-setup no
#         longer carries the second :8090 configUI section (brand-gated, so it
#         only ever fired on a re-branded router) and no longer carries the
#         re-brand string anywhere: uhttpd.admin, staged by the portal's
#         92-tollgate-admin-setup, is the single owner of :8090, and the repair
#         path now DELETES a stale foreign :8090 section, so an upgraded router
#         converges on exactly one owner instead of two bind-fighting ones. The
#         pinned tree carries ZERO occurrences of the old brand literal.
#
# What does NOT change with this pin, so a reader does not have to re-derive it:
# the wired LAN ports stay on br-private (#625), i.e. a cabled client is an
# owner-class client with the admin board, LuCI and internet and no payment step,
# while the guest SSIDs stay on the captive bridge behind the portal and the
# guards in 31-/32-*.nft keep dropping :8090/:8443 and :8080/:443 for br-lan --
# the wire is not a guest.
# PKG_SOURCE_TAG stays v0.6.0-alpha4: the repo-root VERSION file at cec22228 is
# still v0.6.0-alpha4, re-verified by extracting the pinned tarball's own VERSION
# rather than from memory, and enforced on every run by
# test-pkg-tarball-parity.sh Gate B.
# The portal lock is untouched because none of the four commits changes portal
# content -- the only portal-adjacent path in the diff is the module's own
# packaging/portal-build.sh, which is module source, not portal content.
# ---------------------------------------------------------------------------
# pre24 moves the pin and does nothing else -- the same shape as every repin before it:
# the module moved, so PKG_SOURCE_VERSION and PKG_HASH move with it (PKG_HASH is
# never recomputed without a pin move and never left stale across one), and no
# other feed-side file changes.
# The pin is now the merged module main tip 2de7955, and the repo-root VERSION file
# inside that tarball is v0.6.0-rc1, so PKG_SOURCE_TAG moves with it
# (v0.6.0-alpha4 -> v0.6.0-rc1) -- Gate B in test-pkg-tarball-parity.sh compares the two
# and fails the build if they disagree.
# Delta since cec2222 (57 commit(s)):
#   fix(merchant): make the test log capture concurrency-safe (intermittent -race failure) (#622)
#   fix(merchant): a concurrent duplicate of one note is refused before the mint, not raced past its spend-state (#641)
#   fix(valve): a "client not found" answer is only evidence about the MAC it names (#617)
#   ci(ngit): stamp stage 1 from the commit, never the runner clock (#529)
#   fix(packaging): refuse to build a local .ipk without staged portal bundles (#556)
#   fix(utils): hex-encode the fingerprint salt — raw edge bytes corrupted reloads (#571)
#   fix(wallet): no same-body retry after an ambiguous mint outcome — repin gonuts v0.13.0, classify as outcome-unknown (#640) (#660)
#   fix(merchant): a paid purchase whose gate cannot open is an owed entitlement, not a lost one (#403) (#661)
#   test(fleet): require credentials from the environment, not public defaults (#528)
#   fix(merchant): bound the fee precheck against wedged mints (#525) (#533)
#   docs(operator-guide): cover the ssl family and upstream known; regen man pages (#662)
#   fix(cli): bound fw4 reload on the daemon start path — a wedged firewall must not stall the service before Serve (#637) (#654)
#   fix(config): config.json writes are atomic and a missing config is announced (#402 hardening) (#655)
#   fix(config): min_steps floors at 1 — parser accepts the legacy spelling, schema and templates say 1 (supersedes #634, ports fork #104) (#656)
#   ci: enroll in org gitleaks scanning; watch main on push (ports fork #91 + #98's follow-up) (#657)
#   fix(config): refuse an out-of-bounds private_key at config set — a persisted credential the applier will refuse forever is a dead end (#636) (#652)
#   fix(cli): config get no longer returns the identities' Nostr private keys — blanked, reported via secret_set, preserved on save (#635) (#653)
#   test(cloud-lab): conformance fast-subset lane over the PRTA fault proxy (#503) (#535)
#   make: one release-check gate that orchestrates the existing gates — plus the two gate repairs it exposed (#658)
#   release: v0.6.0-rc1 — feature freeze (merge last) (#659)
#   docs(agents): the gonuts bump touches four go.mod files, not three (#647)
#   deps(wallet): bump gonuts-tollgate v0.13.0 — NUT-20 cdk-interop signatures + per-route POST retry policy (#643)
#   docs(readme): the WR3000 25.12 install paragraph gains the feed-shape caveat (#552) (#644)
#   test(packaging): an apk3 dependency-resolution smoke gates the release apk (#645)
#   fix(build): build-sdk-package.sh compiles package main, not main.go alone (#646)
#   fix(lane): resolve the conflict-marker residue #658's rebase left in run-conformance.sh (#663)
#   test(merchant): the owed-grant AUTH assertion polls for its own condition (#664)
#   docs(agents): hardware and VM testing is coordinated through labgrid (#666)
#   docs: decision records rebased — discovery signaling (#621), ADR citations (#626), host-mode admin (#632) (#667)
#   feat(setup): the gateway serves NTP pre-auth — time before payment (#627) (#648)
#   test(packaging): rootfs-container tier for uci-defaults validation — rebase of #530 (#671)
#   test(contract): pin the shipped AP SSID format — rebase of #524 (#672)
#   feat(upstream): cold-start reseller bootstrap — forward the first proof whole (#239 phase 2a) (#629)
#   test(cloud-lab): run-scoped lab runner + shared-host runbook (#557)
#   docs(tests): map the test estate in the parent README (#674)
#   test(cloud-lab): one payment suite against many mints (signet zoo matrix) — rebase of #522 (#673)
#   fix(vendor-ie): explicit 255-byte overflow policy — truncate the mint TLV, report it, never silently diverge (#675)
#   docs(tests): the cloud-lab runbook is in main — drop the stale hedge (#677)
#   fix(upstream): reseller renewals self-deadlock — bootstrap candidate check must not run under paymentMu (#629 follow-up) (#678)
#   test(cloud-lab): #497 crash-window harness — SIGKILL between mint-signed and wallet-save (#676)
# ---------------------------------------------------------------------------
# pre25 moves the pin and does nothing else -- the same shape as every repin before it:
# the module moved, so PKG_SOURCE_VERSION and PKG_HASH move with it (PKG_HASH is
# never recomputed without a pin move and never left stale across one), and no
# other feed-side file changes.
# The pin is now the merged module main tip cb4db7f, and the repo-root VERSION file
# inside that tarball is v0.6.0-rc1, so PKG_SOURCE_TAG moves with it
# (v0.6.0-rc1 -> v0.6.0-rc1) -- Gate B in test-pkg-tarball-parity.sh compares the two
# and fails the build if they disagree.
# Delta since 2de7955 (9 commit(s)):
#   fix(merchant): the business-transaction record — an ambiguous or interrupted payment converges to service or spendable value (#502) (#700)
#   docs(release): re-pin the internal test baseline — 09ea3af5, the #502 convergence included (#701)
#   deps: security sweep — clears all 18 dependabot alerts (x/crypto critical chain) (#681)
#   fix(discovery): recognize both brands' SSIDs so Net4sats can be an upstream — rebase of #618 (#682)
#   test(vm-campaign): the x86-64 VM acceptance lane on ai-legion — first campaign green against the rc1 artifact (#704)
#   docs(changelog): fragment for admin-UI URL contract docs (#698 follow-up) (#699)
#   test(packaging): scope the rebrand gutter's literal ban to code surfaces — prose references are documented and exempt (#692)
#   feat(config)!: entry_ui decides which UI owns :8080/:443 — the board takes the entry pair, LuCI moves to :8090/:8443 (#709)
#   chore(packaging)!: pin the portal at the merged entry_ui revision (#714)
# ---------------------------------------------------------------------------
# pre26 moves the pin and does nothing else -- the same shape as every repin before it:
# the module moved, so PKG_SOURCE_VERSION and PKG_HASH move with it (PKG_HASH is
# never recomputed without a pin move and never left stale across one), and no
# other feed-side file changes.
# The pin is now the merged module main tip 4614ac2, and the repo-root VERSION file
# inside that tarball is v0.6.0-rc1, so PKG_SOURCE_TAG moves with it
# (v0.6.0-rc1 -> v0.6.0-rc1) -- Gate B in test-pkg-tarball-parity.sh compares the two
# and fails the build if they disagree.
# Delta since cb4db7f (7 commit(s)):
#   docs(rc-guide): correct admin-UI port mapping for the entry_ui=board flip (#744)
#   feat(cli): ui links — the router answer behind the ui_links rpcd method (#745)
#   packaging: two pinned SDK eras — 25.12/apk (primary) + 24.10.8/ipk (installed base) (#710)
#   fix(packaging): bcm2709 EXPECTED_ARCH is arm_cortex-a7_neon-vfpv4 — restore the two rc1 matrix rows (#717)
#   fix(packaging): ipk versions need ~ pre-release ordering — raw '-rc1' sorts after the release and blocks the rc1→final upgrade (#738)
#   fix(brands): one assembled brand registry for the whitelabel prefix — rebrand gutter green again (#739)
#   fix(api): serve the :2121 discovery advertisement as application/json (#730)
# ---------------------------------------------------------------------------
# pre27 moves the module pin to the merged main tip b6f7aa74 and does nothing
# else -- the same shape as every repin before it (the module moved, so
# PKG_SOURCE_VERSION and PKG_HASH move with it; PKG_HASH is never recomputed
# without a pin move and never left stale across one).
# The repo-root VERSION file inside that tarball is still v0.6.0-rc1, so
# PKG_SOURCE_TAG is UNCHANGED (Gate B in test-pkg-tarball-parity.sh compares the
# two on every run).
# Delta since 4614ac2 (the pre26 pin):
#   fix(packaging): run the fail-closed admin gate LAST so the credential exists
#     first (#838) -- the module-side half of the gate-last fix the FEED already
#     ships (feed #57 stages the portal's 92 as 999). With this pin both the
#     module's own recipe and the feed's agree that the credential (99) runs
#     before the gate (999).
#   feat(packaging): let the operator choose the admin password at install time
#     (#82) -- carried into the feed by the 99-tollgate-setup the package
#     installs from this tarball.
#   fix(packaging): declare the CA bundle and state the manual-install trust
#     chain (#828) -- the module-side mirror of feed #57.
# This is the release-under-test for the apk-path board fix: pre26 shipped the
# feed's admin gate as 92 (before 99), so a fresh hand-install left the board
# off the air; feed #57 moved it to 999, and this pin brings the module's own
# recipe into agreement.
# ---------------------------------------------------------------------------
# pre28 RE-VENDORS the captive-portal bundle and does nothing else: the module
# pin (b6f7aa74), PKG_SOURCE_TAG and PKG_HASH are UNCHANGED. The portal pin
# moves 752df98 -> 1fe13613 (OpenTollGate/tollgate-captive-portal-site main,
# carrying portal #68 "forced password choice at first login").
#   * vendor.lock.json portal_commit and its file hashes are regenerated from the
#     bundle built at 1fe13613. The guest-portal SPA is byte-identical to
#     752df98 (every guest asset hash is unchanged); only the admin board
#     changed: assets/index-BByUkaK1.js -> index-DIm5Sxi1.js and the admin
#     index.html.
#   * the vendored rpcd plugin (openwrt/rpcd/tollgate) and its ACL changed at
#     this pin and are re-vendored byte-for-byte; the drift guard
#     (.github/scripts/check-vendor-drift.sh) and the lock verify
#     (scripts/build-portal-bundle.sh) both pass locally.
#   * the vendored 92-tollgate-admin-setup is UNCHANGED at this pin.
# ---------------------------------------------------------------------------
# pre29 ships the board + password-UX fixes:
#   * the module pin moves to 67407a96 -- the head of the
#     fix/board-first-run-no-print branch (PR OpenTollGate/tollgate-module-basic-go#850),
#     which STOPS printing the generated admin/WiFi credentials and adds
#     TOLLGATE_PRIVATE_WIFI_PASSWORD. NOTE: that PR is blocked on a required
#     approving review; this pin is the branch head, NOT main, so it must be
#     moved to the merged main commit before the RC is cut.
#   * the portal is re-vendored to c11e6053 (main, PR #70): the pre-auth
#     first-run page that sets root + private-WiFi; rpcd + ACL re-vendored.
#   * feed #71 (already on main) keeps LuCI on the secondary pair (early entry_ui
#     announcer 91-tollgate-admin-ui-mode).
# RC1 (v0.6.0-rc1) -- the release candidate. The only content beyond pre31 is
#   the PIN MOVE to the MERGED module main a2117251, replacing pre31's
#   branch-head pin (4475a16): module #896 (never generate an admin credential)
#   and #897 (read the operator credential from a root-only file too, because
#   apk-tools 3 does not forward the environment to package scriptlets) are both
#   on main now. PKG_HASH moves WITH the pin; the portal lock (c11e6053) and
#   PKG_SOURCE_TAG (v0.6.0-rc1) are deliberately UNCHANGED.
#   PKG_VERSION is 0.6.0_rc1 -- the pre-release line was 0.6.0_rc1_preN and
#   0.6.0_rc1_preN < 0.6.0_rc1 (see the ordering comment above), so a device on
#   pre31 upgrades to rc1 normally.
#   Verified live before this cut (GL-MT3000): apk 25.12.5 + root-only file ->
#   board served; apk + no credential -> board refused (fail closed); opkg
#   24.10.8 + TOLLGATE_ADMIN_PASSWORD env -> board served; tollgate-installer
#   rc19 vs pre31 -> step 4 set the supplied password, no stall, board served.
#
#   v0.6.0-rc2 is the PIN MOVE to the merged module main f89c879, on top of
#   rc1's a2117251: module #902 (the package never SETS a credential — admin or
#   private-WiFi — it only ascertains one and leaves the private AP DISABLED
#   until a passphrase is set) and #903 (VERSION v0.6.0-rc2). PKG_SOURCE_TAG
#   moves with the tarball's VERSION (v0.6.0-rc1 -> v0.6.0-rc2); PKG_HASH moves
#   WITH the pin; the portal lock (c11e6053) is UNCHANGED. PKG_VERSION is
#   0.6.0_rc2, so 0.6.0_rc2 > 0.6.0_rc1 and an rc1 device upgrades normally.
#
#   v0.6.0-rc3 is the PIN MOVE to the merged module main 27baf22: module #907
#   (the package REFUSES to install when root has no password — the preinst exits
#   non-zero on an empty /etc/shadow hash, so nothing is half-installed and the
#   operator is told to `passwd root` and retry). PKG_SOURCE_TAG moves with the
#   tarball's VERSION (v0.6.0-rc2 -> v0.6.0-rc3); PKG_HASH moves WITH the pin; the
#   portal lock (c11e6053) is UNCHANGED. PKG_VERSION is 0.6.0_rc3.
#
#   v0.6.0-rc4 is the PIN MOVE to the merged module main 8a5c8b38: module #913
#   REVERSES rc3's refusal. The package now SETS a FIXED DEFAULT credential
#   (`TollGate`) on root when none exists and marks it PROVISIONAL, and sets the
#   private (management) WiFi key to the same default and ENABLES the AP (rc2/rc3
#   left it disabled). The admin/config UI then forces the owner to choose their
#   own credentials at first login (a separate, post-release portal change). A
#   fixed default is never a random one — a value the owner cannot know is the
#   lockout this work exists to prevent. The package still accepts NO install-time
#   credential, preserves an owner's own, and still fails CLOSED if the default
#   write cannot take. PKG_SOURCE_TAG moves with the tarball's VERSION
#   (v0.6.0-rc3 -> v0.6.0-rc4); PKG_HASH moves WITH the pin; the portal lock
#   (c11e6053) is UNCHANGED. RC5 advances PKG_VERSION to 0.6.0_rc5 for the
#   merged module cf7cad34 (#940, bounded mint registration); PKG_SOURCE_TAG
#   stays v0.6.0-rc4 because the module repo-root VERSION is unchanged at that
#   commit, and the portal lock is UNCHANGED.
# v0.6.0 is the stable release of the rc6 code. The module release commit
# 9364f2e adds VERSION/CHANGELOG/RELEASE-NOTES only; runtime code is still
# cf7cad3. The post-rc6 feature commits on module main are not part of it.
PKG_VERSION:=0.6.0
# PKG_SOURCE_VERSION is the upstream source pin: an immutable 40-char COMMIT
# SHA, NOT a tag and NOT a branch. A shared community feed must not chase a
# moving branch (hash churn, unreproducible builds, every consumer gets
# untested tip), so we pin the commit. This is the tip of main; main's CHANGELOG
# carries "[v0.6.0-alpha2]". pre6 advances the pin from 373770a to d0cb92f2
# (module #404: the 90-tollgate-captive-portal-symlink cache-bust) so the feed
# no longer needs its own 91-... workaround. pre9 advances the pin to 125f6a0
# (module #421, the runtime-downgrade recovery — with #420, the MarkUnreachable
# callback, already beneath it), replacing the interim 66c1f70 (#410) pin.
# pre11 advances the pin to 170b4bd (module #449: the netifd wireless-status
# Wi-Fi scan that replaces the uci-name iwinfo call; #458: captive-LAN access to
# the admin board on :8090/:8443), replacing the 125f6a0 (#421) pin.
# pre15 advances the pin to 42496214 — module main TIP (0 commits behind main;
# 5 commits past the v0.6.0-alpha4 tag), replacing the 170b4bd (#449/#458) pin.
# .portal.commit at this commit is 51a1429 — the portal pin vendor.lock.json now
# carries. Compared with 170b4bd it adds the #513 nodogsplash / pre-auth :443 /
# private-subnet work, #517's portal repin + shipped-bytes guard, and the CU110
# swap-fee pre-check fix.
# pre16 advances the pin to 2796d96c — module main TIP (0 commits behind main;
# 20 commits past the v0.6.0-alpha4 tag), replacing the pre15 42496214 pin.
# .portal.commit at 2796d96c is STILL e6fe0e0e; the lock is deliberately pinned
# one portal commit AHEAD of it, at 4c092e0 (portal #62, the fail-closed :8090
# admin credential fix), because the FEED — not the module tarball — ships the
# rpcd plugin, the rpcd ACL, 92-tollgate-admin-setup and the built admin SPA.
# See the pre16 block above for the full reasoning.
# pre17 left this pin, PKG_SOURCE_TAG, the portal lock and PKG_HASH UNCHANGED
# from pre16, deliberately: the audit showed the missing nftables fragment was
# already in the 2796d96c tarball, so a module change would have been
# unnecessary churn on a community feed (see the pre17 block above). pre18 MOVES
# the pin and the hash together and leaves PKG_SOURCE_TAG and the portal lock
# alone, for the reasons in the pre18 block above. The pre18 pin moved twice
# inside one unreleased version: #29 merged it at cfbfff5a, and this change takes
# it to 33186bb3, the module main TIP that carries the rest of the pre18 content.
# Re-using the version string is deliberate and safe: release-publish.yml is
# tag-triggered, no v0.6.0-alpha4-pre18 tag or asset exists (the newest published
# release is v0.6.0-alpha4-pre17), and nothing is offered to a device until that
# tag is cut — so `0.6.0_alpha4_pre18` still names exactly one set of bytes.
# pre19 advances the pin to afc86b3f — the merged module main TIP (0 commits
# behind main), replacing the pre18 33186bb3 pin — and moves PKG_HASH WITH it
# (the PKG_HASH block below carries the recalibration). The 13 commits between
# those two pins ARE the pre19 module content: #596 (the degradation path —
# attributed ndsctl interruptions, bounded escalations, and a startup
# reconciliation of NoDogSplash's authorisations), #598 (carry the
# socket-scoped client identity on every client-scoped route), #599/#594/#600
# (the br-mgmt ADR, the captive-side product decision, and the fold of #599's
# review findings into that ADR — docs only), #584 (run the testenv-gated
# merchant tests in the CI lane), #605 (one device code — hostname, captive SSID
# and private SSID agree), #606 (carry golang.org/x/time in src/cli/go.mod so
# the pre-PR gate passes in default module mode), #602 (withdraw the
# install-order safety claim from the redirect-https decision — docs only), #608
# (the payment pre-flight's test seam is per merchant — fixes the intermittent
# -race failure), #603 (the board-is-the-default-face ADR, its cross-links and
# the release gate — docs only), #610 (the repair path's portal banner commits
# on the shared value — the #605 review F1-F5 fix) and #609 (the module repins
# its captive portal to portal main and gates the admin board's redirect rule).
# Without this move the release tag would ship module bytes from before all of
# them.
# It drives the download URL/tarball name and the SHA-named build dirs below —
# never the package version — so the two can differ legally.
# pre22 advances the pin to 8b9ba86e — module main TIP (0 commits behind
# main), replacing the 74cd6f99 pin. Exactly ONE commit separates them: #638,
# the :2121 owner-network exemption in
# packaging/files/etc/nftables.d/30-backend-firewall.nft (see the pre22 block
# above). PKG_SOURCE_TAG and the portal lock are deliberately left alone for the
# reasons recorded in that block.
# pre23 advances the pin to cec22228 -- module main TIP (0 commits behind main),
# replacing the 8b9ba86e pin. FOUR commits separate them (#604, #612, #573, #649
# -- subjects in the pre23 block above). PKG_SOURCE_TAG and the portal lock are
# deliberately left alone: the tarball's own VERSION file is still
# v0.6.0-alpha4 (Gate B enforces it on every run), and none of the four touches
# portal content.
# RC1 advances the pin to a2117251 -- the MERGED module main (PRs #896 + #897).
# RC2 advances it to f89c879, RC3 to 27baf22, RC4 to 8a5c8b38 -- the MERGED
# module main after #913 (the fixed-default-credential reversal) -- and RC5 to
# cf7cad34, the MERGED module main after #940 (bounded mint registration).
# v0.6.0 pins 9364f2e -- the release commit on top of cf7cad3 that only
# records VERSION=v0.6.0, the assembled changelog and the release notes.
PKG_SOURCE_VERSION:=9364f2e02ee86805c03fbd687ddc01ea4cd938a3
# PKG_SOURCE_TAG names the upstream release this commit belongs to. It is used
# ONLY for the version string baked into the binaries, so a tester sees which
# release the build came from instead of a bare SHA.
# It MUST equal the repo-root VERSION file at PKG_SOURCE_VERSION — upstream's
# own builds substitute exactly that value into 99-tollgate-setup's
# __TOLLGATE_VERSION__ (packaging/Makefile: TOLLGATE_DISPLAY_VERSION) and the
# feed's install recipe substitutes this variable for the same placeholder. The
# 2796d96c pin carries VERSION=v0.6.0-alpha4 — the SAME value the outgoing
# 42496214 pin carried (the 170b4bd pin before it carried v0.6.0-alpha2), each
# verified by extracting the pinned tarball's own VERSION
# (`tar xzf <tarball> -O <dir>/VERSION`) rather than from memory — so pre16
# leaves this variable UNCHANGED, and pre17 re-verified it the same way against
# the SAME pin (test-pkg-tarball-parity.sh Gate B now does that check on every
# run, so it can no longer be a thing someone remembers to do by hand).
# pre19 re-verified it the same way against the NEW pin (afc86b3f): the
# repo-root VERSION file there is still v0.6.0-alpha4, so this variable stays
# UNCHANGED — Gate B enforces the equality on every run.
# Do not assume that is always so: it moved
# alpha2 -> alpha4 at pre15. A stale tag is a live defect, not a mislabel: it
# writes a setup marker no upstream build writes, and an unchanged marker sends
# an upgrade down 99-tollgate-setup's same-version path where the new full-setup
# work never runs.
# v0.6.0 is the first stable tag: the repo-root VERSION at 9364f2e is
# v0.6.0, so the binary and the setup marker both report the stable release.
PKG_SOURCE_TAG:=v0.6.0
# Short SHA for that human-facing version string; the full SHA stays in
# GitCommit, which is what a bug report should quote.
PKG_SOURCE_SHA7:=$(shell printf '%s' $(PKG_SOURCE_VERSION) | cut -c1-7)
# PKG_RELEASE resets to 1 on a PKG_VERSION bump. The captive-portal and admin
# SPAs are built IN CI (scripts/build-portal-bundle.sh) and staged into files/
# for this recipe; upstream gitignores them and only produces them via `npm run
# build`. Without the CI build the package ships splash.html referencing
# /assets/*.js|css that were never built and the portal died with "disallowed
# MIME type (text/html)" / NS_ERROR_CORRUPTED_CONTENT.
PKG_RELEASE:=1

PKG_SOURCE:=tollgate-module-basic-go-$(PKG_SOURCE_VERSION).tar.gz
# The trailing '?' is load-bearing: OpenWrt's scripts/download.pl appends
# "/$(PKG_SOURCE)" to PKG_SOURCE_URL before fetching, so the '?' turns that
# suffix into a query string codeload ignores and leaves the COMMIT SHA as the
# ref. Without it the request would be .../tar.gz/<sha>/<filename> and 404.
# Verified: the exact URL download.pl constructs (with the '?' and the
# PKG_SOURCE suffix) returns this tarball, sha256 == PKG_HASH below.
# Re-calibrated for the 7cd1882 repin: replaying the identical construction for
# the OUTGOING pin (089e876) reproduced the previously committed
# ec27e23cc3f6676bd586b81f12d3be049207206358cadb6ce53d259873111d57 exactly,
# which is what makes the method — and therefore the new hash below — trustworthy.
# pre11 re-calibrated for the 170b4bd pin: the same construction
# (codeload .../tar.gz/<sha>?) yields this tarball, sha256 == PKG_HASH below.
# pre15 re-calibrated the same way for the 42496214 pin: replaying the identical
# construction (curl -fsSL '<PKG_SOURCE_URL>$(PKG_SOURCE)', i.e. the '?' plus the
# PKG_SOURCE suffix) for the OUTGOING pin (170b4bd) reproduced the previously
# committed be7f40a6751420943ae1c547e2aafb74681dedf17839d0b4b6e3c9b4716125dd
# exactly, so the identical construction for 42496214 yielded
# 4b44ee5fefaca57aea7c7acde57a75bad5c4bdb49f67c1fe1a663b4d14a5e119 (the value
# committed through pre15).
# pre16 re-calibrated identically: the SAME construction for the OUTGOING pin
# (a6eb12dc) reproduced that pin's previously committed
# 1027c4f01e4aa755ec02b88eeb7405488776655d5c8e76237036b00a4451c955 exactly, so
# the same construction for 2796d96c yields
# 132ebf00dae70b5820eff571b6f1bb66a22f61755f93647b412674baed44ce8c — the value
# committed below (see the PR body for the recorded command output). Replaying
# the OUTGOING pin is the point: it proves the URL form and the hashing method,
# which a fresh download hashing to *something* would not.
# pre17 does NOT recalibrate: the pin did not move, so the hash cannot change
# (recomputing it would be a no-op dressed up as verification). It was re-derived
# anyway as a control — re-downloading 2796d96c with the construction above
# reproduces 132ebf00… — and test-pkg-tarball-parity.sh Gate A now compares the
# tarball's sha256 against this variable on every run, so a future pin bump that
# forgets to recalibrate fails a test instead of failing the SDK download.
# pre18 re-calibrated on the second half of its pin move exactly as the earlier
# bumps did: replaying the identical construction for the OUTGOING pin (cfbfff5a)
# reproduced that pin's committed
# 69e3910a33b75c6221e3b0c62a7d1c76683f88f7c8d0651db8ebe686adb54a47 exactly, so
# the same construction for 33186bb3 yields
# 872892c066cdefd340b3d0f140ad4815e2375165e3130a0d4efbeb05a5568279 — the value
# committed below (the recorded command output is in this PR's body). It was
# re-downloaded a second time and hashed to the same value, which is the
# immutability the pin relies on.
# pre19 re-calibrated on its pin move exactly as every earlier bump did:
# replaying the identical construction for the OUTGOING pin (33186bb3)
# reproduced that pin's committed
# 872892c066cdefd340b3d0f140ad4815e2375165e3130a0d4efbeb05a5568279 exactly, so
# the same construction for afc86b3f yields
# e449a2ece6af63c1fabaf544833bfecf4839598680c0f17aaf866da164d363e2 — the value
# committed below (codeload reports 1445890 bytes for it). A PKG_HASH is NEVER
# carried across a pin move: Gate A below fails a moved pin whose hash was not
# recalibrated, and this value comes from a fresh download of the NEW pin, not
# from the outgoing one.
# Note the Makefile carries exactly ONE PKG_SOURCE_URL form. The two plausible
# variants were tried and rejected (command output in the PR body): the same URL
# WITHOUT the '?' requests `.../tar.gz/<sha>/<name>` and 404s, and the tag form
# `.../tar.gz/v0.6.0-alpha4?` resolves 200 but hashes DIFFERENTLY
# (28d63edb…), i.e. it is not the commit tarball this pin builds from.
# pre22 re-calibrated on its pin move exactly as every earlier bump did:
# replaying the identical construction for the OUTGOING pin (74cd6f99)
# reproduced that pin's committed
# 3f281ce2c9c28e8c8eaf02567115c62c7b3c7674246c407d45cdf9e97edcb57e exactly
# (codeload reports 1486136 bytes for it), so the same construction for
# 8b9ba86e yields
# b439a433143f6261653d6de50e71658e7343366cf4306acdd3a221bb15d88271 — the value
# committed below (codeload reports 1491187 bytes for it). A PKG_HASH is NEVER
# carried across a pin move: Gate A below fails a moved pin whose hash was not
# recalibrated, and this value comes from a fresh download of the NEW pin, not
# from the outgoing one.
# pre23 re-calibrated on its pin move exactly as every earlier bump did:
# replaying the identical construction for the OUTGOING pin (8b9ba86e)
# reproduced that pin's committed
# b439a433143f6261653d6de50e71658e7343366cf4306acdd3a221bb15d88271 exactly
# (codeload reports 1491187 bytes for it), so the same construction for
# cec22228 yields
# c7a7c85481a438e87219a3113bb1363f8d24a1acf25b810a21bcf0ac43bbe347 -- the value
# committed below (codeload reports 1564227 bytes for it). A PKG_HASH is NEVER
# carried across a pin move: Gate A below fails a moved pin whose hash was not
# recalibrated, and this value comes from a fresh download of the NEW pin, not
# from the outgoing one.
# RC1 re-calibrated on its pin move: a fresh download of the a2117251 tarball
# yields
# 60a8a10dcb6870c8d0641325f463e3316fdf27f96d15a6eb784fb7f497e9eebd -- the value
# committed below (codeload reports 1873103 bytes for it).
# RC4 re-calibrated on its pin move: a fresh download of the 8a5c8b38 tarball
# yields
# 1a391ca26b41acf921d22ef4f87758c1c701553b3bbaad2326b5562269e51a86 -- the value
# committed below (codeload reports 1877402 bytes for it).
# RC5 re-calibrated on its pin move: a fresh download of the cf7cad34 tarball
# yields
# 0dd6df217872b3836dd484c0a8110019c51372cff8c1d0e9e21bbe8a081f53cd -- the value
# committed below (codeload reports 1884063 bytes for it).
PKG_SOURCE_URL:=https://codeload.github.com/OpenTollGate/tollgate-module-basic-go/tar.gz/$(PKG_SOURCE_VERSION)?
# v0.6.0 re-calibrated with the same construction. Replaying it for the
# outgoing pin reproduced 0dd6df21... exactly, so the value below is trustworthy:
#   sha256(https://codeload.github.com/.../tar.gz/9364f2e...?/tollgate-module-basic-go-9364f2e....tar.gz)
# = f010e7559e0fa116aae9caf76c8665494c2839d08efccfa25fe6e46441c6a868
PKG_HASH:=f010e7559e0fa116aae9caf76c8665494c2839d08efccfa25fe6e46441c6a868

PKG_MAINTAINER:=Felix <felix@tollgate.me>
PKG_LICENSE:=GPL-3.0-only
PKG_LICENSE_FILES:=LICENSE

# PKG_BUILD_DIR points at the tarball's src/ directory: that is where the main
# module's go.mod lives, so golang-package.mk operates on the module root and
# the `replace ./xxx` directives resolve to sibling directories in the tree.
# It stays SHA-named (PKG_SOURCE_VERSION) because a codeload tarball of a
# COMMIT extracts to tollgate-module-basic-go-<full-sha>/ — it must NOT follow
# PKG_VERSION. (A tag-based pin extracted to <repo>-<tag>/ instead; switching
# the pin to a SHA moved this directory name with it, which is why it is
# derived from PKG_SOURCE_VERSION rather than written out.)
PKG_BUILD_DIR:=$(BUILD_DIR)/tollgate-module-basic-go-$(PKG_SOURCE_VERSION)/src

# PKG_TARBALL_DIR is the tarball extraction root (parent of PKG_BUILD_DIR).
# Build/Prepare extracts the WHOLE upstream tarball there, so packaging/files/
# — the OpenWrt-shaped runtime files — survives as a sibling of src/ and can
# be referenced by the install recipe below. Nothing is vendored into this
# feed; the files ride along with the upstream release tarball. SHA-named for
# the same reason as PKG_BUILD_DIR (see above).
PKG_TARBALL_DIR:=$(BUILD_DIR)/tollgate-module-basic-go-$(PKG_SOURCE_VERSION)

PKG_BUILD_DEPENDS:=golang/host
PKG_BUILD_PARALLEL:=1
PKG_BUILD_FLAGS:=no-mips16

GO_PKG:=github.com/OpenTollGate/tollgate-module-basic-go
# The service is the module-root main package (src/main.go). Building it pulls
# in every sub-module via the main go.mod's replace graph.
GO_PKG_BUILD_PKG:=$(GO_PKG)

# Version injection. src/cli is its own sub-module, so the import path keeps
# the /src segment (matches how upstream's CI injects these values). Version is
# built from PKG_SOURCE_TAG (the release this commit belongs to) plus the short
# COMMIT SHA, so a tester running `tollgate version` sees both the release and
# the exact commit — the SHA alone does not identify the release, and the
# apk-legal PKG_VERSION ("0.6.0_alpha2_pre2") is not what upstream would tag.
# GitCommit carries the full SHA.
GO_PKG_LDFLAGS_X:= \
	$(GO_PKG)/src/cli.Version=$(PKG_SOURCE_TAG)-g$(PKG_SOURCE_SHA7) \
	$(GO_PKG)/src/cli.GitCommit=$(PKG_SOURCE_VERSION) \
	$(GO_PKG)/src/cli.BuildTime=$(SOURCE_DATE_EPOCH)

# NOTE on the golang-package.mk include path:
#   In openwrt/packages the golang helpers live at ../../lang/golang/ relative
#   to a net/ package directory, so we anchor there. (In the standalone
#   src-git feed this line is `include $(TOPDIR)/feeds/packages/lang/golang/
#   golang-package.mk` instead.)
include $(INCLUDE_DIR)/package.mk
include ../../lang/golang/golang-package.mk

# +ca-bundle is a RUNTIME dependency (TLS trust), not a build dependency: the
# gateway talks to Cashu mints and Lightning over TLS using the system root pool
# only, so an image with no CA store cannot verify a payment. The installer used
# to paper over that by fixing the box first; installing the package alone has to
# work, so the dependency is declared. (The failure that surfaced it is in this
# commit's message, not here.)
#   ca-bundle is Architecture: all and `Provides: ca-certs`, and is present on
#   BOTH lanes -- 24.10 opkg index (ca-bundle 20260816-r1, aarch64_cortex-a53 and
#   mips_24kc) and the 25.12 apk index -- so the solver resolves it either way.
#   Naming ca-certificates instead would pin a single provider of ca-certs.
# Mirrored by the module repo's own recipe (packaging/Makefile with
# tests/packaging/apk-install-resolution_test.sh) in
# OpenTollGate/tollgate-module-basic-go#828; that half is NOT in this diff.
define Package/tollgate-wrt
	SECTION:=net
	CATEGORY:=Network
	SUBMENU:=Captive Portals
	TITLE:=TollGate - Cashu-powered WiFi Payment Gateway
	URL:=https://tollgate.me
	DEPENDS:=+nodogsplash +jq +ca-bundle +kmod-loop +kmod-fs-ext4 +e2fsprogs +losetup $(GO_ARCH_DEPENDS)
endef

define Package/tollgate-wrt/description
	TollGate turns an OpenWrt router into a Cashu-powered payment gateway
	for internet access. Customers pay in sats (time- or data-based); the
	router gates network access via NoDogSplash and sweeps balances to
	configured Lightning addresses.
endef

define Package/tollgate-wrt/conffiles
/etc/tollgate/config.json
/etc/tollgate/install.json
/etc/tollgate/identities.json
/etc/nftables.d/20-nds-enforce.nft
endef

# Deterministic extraction + layout diagnostic. Upstream's go.mod lives in a
# tarball subdirectory (src/), and golang-package.mk expects go.mod at
# $(PKG_BUILD_DIR)/go.mod. Extract to $(BUILD_DIR) so $(PKG_BUILD_DIR) (the
# src/ subdir) is reliably populated, and print the layout so CI logs show
# whether the go.mod-not-found issue is extraction or deeper in golang-build.sh.
#
# NOTE: use `-xf <file>` explicitly, NOT `$(TAR_OPTIONS)`. OpenWrt defines
# TAR_OPTIONS:=-xf -` (read archive from stdin), which only works when the
# archive is piped in. Here the archive is a downloaded file in $(DL_DIR), so
# we must name it directly on the command line.
define Build/Prepare
	mkdir -p $(BUILD_DIR)
	$(TAR) -C $(BUILD_DIR) -xf $(DL_DIR)/$(PKG_SOURCE)
	$(Build/Patch)
	@echo "=== PKG_BUILD_DIR = $(PKG_BUILD_DIR) ==="
	@ls -la $(PKG_BUILD_DIR)
	@test -f $(PKG_BUILD_DIR)/go.mod && echo "go.mod: OK" || { echo "go.mod: MISSING"; exit 1; }
endef

# Build both binaries: the service via the framework helper, then the CLI from
# its separate module directory.
#
# WHY this override is REQUIRED (not stylistic): the CLI is its own Go module
# (`module tollgate-cli`, go.mod at src/cmd/tollgate-cli/go.mod), SEPARATE from
# the main module golang-package.mk operates on. GO_PKG_BUILD_PKG cannot cross
# module boundaries — the framework's Build/Compile runs `go install` inside the
# CURRENT module (src/), so it can only build packages in the main module
# (github.com/OpenTollGate/tollgate-module-basic-go); pointing GO_PKG_BUILD_PKG
# at the CLI's import path would fail. Hence the CLI must be built manually
# from its own module dir, reusing the framework's exported cross-compile
# environment. Upstream PR #125 tried to avoid this by restructuring the Go
# source (src/ -> repo root) but was abandoned (~120 files, never rebased), so
# this override is the supported way to ship both binaries from one package.
#
# Make runs each recipe line in a SEPARATE shell, so the cross-compile
# environment set up by GoPackage/Build/Compile does NOT carry over to the
# second recipe line. We must re-establish it via $(GO_PKG_VARS), which adds
# `go` to PATH and exports GOOS/GOARCH/GOARM/GOMIPS/CGO_ENABLED/CC/GOCACHE/
# GOMODCACHE — exactly what the framework uses. The src/cli -X symbols are
# harmless no-ops for the CLI module (it does not contain them); the CLI's OWN
# version is the main-package `main.version`, so it is injected explicitly
# below (without it, `tollgate --version` reports the "dev" sentinel).
define Build/Compile
	$(call GoPackage/Build/Compile)
	cd $(PKG_BUILD_DIR)/cmd/tollgate-cli && \
		$(GO_PKG_VARS) go build -trimpath \
			-ldflags "$(GO_PKG_LDFLAGS_X:%=-X %) -X main.version=$(PKG_SOURCE_TAG)-g$(PKG_SOURCE_SHA7)" \
			-o $(GO_PKG_BUILD_BIN_DIR)/tollgate-cli .
# The CVM control-plane daemon (src/cmd/tollgate-cvm, its own module): the
# THIRD binary upstream ships (packaging/Makefile PREBUILT_CVM). Built with
# NO version ldflags on purpose -- the daemon's build identity travels in
# its CEP-6 announcement pubkey, and upstream's own lanes stage it the same
# way (local-build-ipk.sh, build-sdk-package.sh). Upstream broke its apk
# lane for exactly this omission (#1020), then added the generated build
# contract (upstream #1021: packaging/build-contract.json IN the release
# tarball) so feeds stop re-deriving the binary set by hand.
#
# PRESENCE-CONDITIONAL, deliberately: the current pin (cf7cad3) predates
# the daemon's landing, and OpenWrt recipes must build what the PINNED tree
# contains, not what upstream main contains. The contract fence
# (test-build-contract.sh Gate 1) refuses a pin that carries the contract
# but not the stanza -- and the contract lands in the same tree that
# guarantees the module exists -- so from the next repin the conditional is
# always-true and the fence owns the set. Older pins skip both halves.
	if [ -d $(PKG_BUILD_DIR)/cmd/tollgate-cvm ]; then \
		cd $(PKG_BUILD_DIR)/cmd/tollgate-cvm && \
			$(GO_PKG_VARS) go build -trimpath \
				-o $(GO_PKG_BUILD_BIN_DIR)/tollgate-cvm .; \
	fi
endef

define Package/tollgate-wrt/preinst
#!/bin/sh

[ -n "$${IPKG_INSTROOT:-}" ] && exit 0

# No credential gate here any more. rc3 REFUSED to install when root had no
# password (the :8090 board's login is checked against root's /etc/shadow hash,
# and rpcd accepts ANY password while it is empty). rc4 reverses that: the
# package's 99-tollgate-setup sets a FIXED default (`TollGate`) on root when none
# exists and marks it PROVISIONAL, and the admin/config UI forces a change at
# first login — so a password-less install is never left unauthenticatable and
# never locks the operator out. Mirrors the module's own preinst (now a no-op).

# Record the install timestamp so the captive portal / wizard can show it.
if [ -f /etc/tollgate/install.json ]; then
	CURRENT_TIMESTAMP=$$(date +%s)
	if ! jq ".install_time = $$CURRENT_TIMESTAMP" /etc/tollgate/install.json > /tmp/install.json.tmp; then
		echo "Error: Failed to update install_time using jq" >&2
		exit 1
	fi
	if ! mv /tmp/install.json.tmp /etc/tollgate/install.json; then
		echo "Error: Failed to move temporary file to /etc/tollgate/install.json" >&2
		exit 1
	fi
else
	mkdir -p /etc/tollgate
	CURRENT_TIMESTAMP=$$(date +%s)
	if ! echo "{\"install_time\": $$CURRENT_TIMESTAMP}" > /etc/tollgate/install.json; then
		echo "Error: Failed to create /etc/tollgate/install.json" >&2
		exit 1
	fi
fi

exit 0
endef

define Package/tollgate-wrt/postinst
#!/bin/sh

[ -n "$${IPKG_INSTROOT:-}" ] && exit 0

# Run the oneshot UCI defaults immediately so an install on a running router
# takes effect without waiting for the next boot, THEN RELOAD THE SERVICES.
#
# The reloads are not belt-and-braces, they are the difference between an
# installed package and an applied one. All three scripts above only WRITE
# config: at boot that is enough, because procd reads the config as it brings
# each service up. On an install onto a RUNNING router it is not — firewall,
# dnsmasq, uhttpd and nodogsplash keep the config they loaded when they started,
# so the box goes on enforcing the previous state. Measured on the bench
# GL-MT3000 (pre17, install without reboot): the admin guard chain was absent
# until a manual `fw4 reload`; :8090 served LuCI (uhttpd.main home=/www) instead
# of the admin board; icon-colour.png resolved against the wrong webroot; the
# nodogsplash redirect chains were missing while 20-nds-enforce.nft still
# rejected; and IPv6 RAs were still advertised because dhcp.lan.ra=disabled was
# never loaded.
#
# This block is a VERBATIM port of the sequence the module's own postinst runs
# (packaging/Makefile at PKG_SOURCE_VERSION, the "Restarting network..." block),
# so the module's build and this feed's package reload the same set in the same
# order. The network restart can take br-lan/br-private down, hence the wait
# before the services that bind to them are reloaded.
wait_for_iface() {
	local iface="$$1" count=0
	while [ $$count -lt 15 ]; do
		[ -d "/sys/class/net/$$iface" ] && return 0
		sleep 1
		count=$$((count + 1))
	done
	echo "Warning: $$iface did not appear within 15 s" >&2
	return 1
}

# Run the uci-defaults scripts the package just installed, in the SAME order the
# module's own packaging does: captive-portal symlink (90), the entry_ui mapping
# announcement (91), credential setup (99), then the fail-closed admin gate LAST
# (999). The gate refuses to serve the admin board unless it can find a
# credential, so it MUST run after 99-tollgate-setup has created one -- running
# it first on a fresh flash fails closed and locks the operator out. And 91 MUST
# run before 99: 99 resolves board-vs-luci from /etc/tollgate/entry-ui-mapping,
# so without the early announcement it resolves `luci`, puts LuCI on the entry
# pair, and the gate (999) then strips that pair to hand it to the board --
# leaving LuCI listenerless (the pre28 bench finding). This list names INSTALLED
# paths, so it must track the install recipe below.
for script in /etc/uci-defaults/90-tollgate-captive-portal-symlink \
              /etc/uci-defaults/91-tollgate-admin-ui-mode \
              /etc/uci-defaults/99-tollgate-setup \
              /etc/uci-defaults/999-tollgate-admin-setup; do
	if [ -x "$$script" ]; then
		echo "Running $$script ..."
		"$$script" || echo "Warning: $$script exited with code $$?" >&2
	fi
done

echo "Restarting network..."
/etc/init.d/network restart 2>/dev/null || true
wait_for_iface br-lan
wait_for_iface br-private || echo "Note: br-private not found — this is expected on devices without a private network configured."

# The uplink lease can arrive only AFTER the restart above, so the private subnet
# chosen at uci-defaults time may now collide with the upstream — a router that
# answers for the upstream gateway's own address breaks DNS. Re-check now that
# the uplink is up, and reload the network only if the private subnet had to move.
# (Mirrors the module's packaging/Makefile at PKG_SOURCE_VERSION — module #926.)
if [ -x /etc/uci-defaults/99-tollgate-setup ]; then
    ( TOLLGATE_SETUP_LIB_ONLY=1 . /etc/uci-defaults/99-tollgate-setup 2>/dev/null
      if command -v recheck_private_subnet >/dev/null 2>&1; then
          recheck_private_subnet && /etc/init.d/network restart 2>/dev/null || true
      fi )
fi

echo "Reloading remaining services..."
wifi reload 2>/dev/null || true
/etc/init.d/firewall reload 2>/dev/null || true
/etc/init.d/dnsmasq restart 2>/dev/null || true
/etc/init.d/uhttpd restart 2>/dev/null || true
# Fail loud when the captive portal cannot serve: an aborted opkg/apk
# transaction can orphan-remove runtime deps and leave zero-byte husks
# (nodogsplash binary/init). Installing "successfully" with a dead portal
# hides the damage until every downstream test fails opaquely.
if [ ! -s /usr/bin/nodogsplash ] || [ ! -s /etc/init.d/nodogsplash ]; then
	echo "ERROR: nodogsplash binary or init script is empty (zero bytes) —" >&2
	echo "the install transaction likely aborted and orphan-removed runtime" >&2
	echo "deps. Reinstall nodogsplash, then reinstall this package." >&2
	echo "Refusing to claim success with a dead portal." >&2
	exit 1
fi
/etc/init.d/nodogsplash restart 2>/dev/null || true

if [ -x /etc/init.d/tollgate-wrt ]; then
	# stop/start, not restart: an in-place apk/opkg upgrade must execute the NEW
	# binary, and the daemon has to come up AFTER the reloads above.
	/etc/init.d/tollgate-wrt enable 2>/dev/null || true
	/etc/init.d/tollgate-wrt stop 2>/dev/null || true
	/etc/init.d/tollgate-wrt start 2>/dev/null || true
else
	echo "Warning: /etc/init.d/tollgate-wrt not found, skipping service start" >&2
fi

exit 0
endef

# Runtime files are installed from the upstream source tarball's
# packaging/files/ directory (see PKG_TARBALL_DIR above); the binaries install
# lines use $(GO_PKG_BUILD_BIN_DIR) and stay unchanged.
#
# The captive portal + admin SPAs are staged under this repo's files/ by the
# CI build (scripts/build-portal-bundle.sh, build-in-CI rule #335), so the
# install lines below consume what CI produced. They are NOT vendored/committed.
# There is no welcome.html install line any more: it used to be MODULE-owned and
# shipped from the module source tarball, but the module deleted it at #517 and
# no pin since (pre15's 42496214, nor pre16's / pre17's 2796d96c) carries it —
# see the install recipe below and test-devendored.sh Gate D.
#
# One runtime directory is NOT a hand-kept list: etc/nftables.d/ is staged by
# glob so a module-side fragment cannot be forgotten (pre17 fix — see the
# recipe line and test-pkg-tarball-parity.sh). Every other path here is an
# explicit file, and test-pkg-tarball-parity.sh Gates C/E fail if any of them
# stops resolving in the pinned tarball or if the tarball grows a file outside
# the one documented exclusion (the CI-built portal bundle's tree).
define Package/tollgate-wrt/install
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(GO_PKG_BUILD_BIN_DIR)/tollgate-module-basic-go $(1)/usr/bin/tollgate-wrt
	$(INSTALL_BIN) $(GO_PKG_BUILD_BIN_DIR)/tollgate-cli $(1)/usr/bin/tollgate
	@if [ -e $(GO_PKG_BUILD_BIN_DIR)/tollgate-cvm ]; then \
		$(INSTALL_BIN) $(GO_PKG_BUILD_BIN_DIR)/tollgate-cvm $(1)/usr/bin/tollgate-cvm; \
	fi

	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/etc/init.d/tollgate-wrt $(1)/etc/init.d/

	$(INSTALL_DIR) $(1)/etc/uci-defaults
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/etc/uci-defaults/90-tollgate-captive-portal-symlink $(1)/etc/uci-defaults/
	# The early entry_ui mapping announcer is FEED-owned (not the module
	# tarball): it exists so 99-tollgate-setup, which runs BEFORE the board's
	# 92/999, resolves the same board-vs-luci mapping and puts LuCI on the
	# secondary pair instead of the entry pair. See the file's header and
	# test-uci-defaults-order.sh.
	$(INSTALL_BIN) $(PKG_MAKEFILE_DIR)files/uci-defaults/91-tollgate-admin-ui-mode $(1)/etc/uci-defaults/
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/etc/uci-defaults/99-tollgate-setup $(1)/etc/uci-defaults/
	# 99-tollgate-setup ships with a literal __TOLLGATE_VERSION__ placeholder in
	# SETUP_VERSION= and MUST be substituted at install time. Both of upstream's
	# own packaging paths do exactly this (packaging/Makefile substitutes
	# $(TOLLGATE_DISPLAY_VERSION), packaging/local-build-ipk.sh substitutes
	# $PKG_VERSION), and upstream's script only falls back to guessing when the
	# placeholder is still present — a fallback that reads /usr/lib/opkg/status,
	# which does not exist on apk-based (OpenWrt 25.x) systems, so an
	# unsubstituted file would make every router write SETUP_VERSION
	# "unsubstituted" into /etc/tollgate-setup-done. The script re-runs full
	# setup when that marker changes, so a wrong value silently breaks the
	# version-bump re-setup path.
	# The substituted value is the repo-root VERSION file's content
	# (PKG_SOURCE_TAG), matching upstream's own builds so the marker is
	# identical when the real tag build lands.
	$(SED) 's|__TOLLGATE_VERSION__|$(PKG_SOURCE_TAG)|g' $(1)/etc/uci-defaults/99-tollgate-setup

	$(INSTALL_DIR) $(1)/etc/nftables.d
	# Stage the WHOLE module-owned etc/nftables.d/ directory by WILDCARD, never a
	# hand-kept list of filenames. pre16 listed 20-nds-enforce.nft and
	# 30-backend-firewall.nft explicitly, so when the module added
	# 31-admin-board-not-guest-reachable.nft (#566, the :8090 admin board is
	# unreachable from the guest network) the file existed in the source tarball
	# and was simply never staged: the published pre16 package shipped two of
	# the three fragments, and on the bench MT3000 :8090 still answered HTTP 200
	# from a br-lan (guest) client — the exact thing #566 was merged to prevent.
	# Nothing failed: the package built, release-publish went green and
	# SHA256SUMS verified, because a hand-maintained install list has no way to
	# notice a new upstream file.
	#
	# The shell expands the glob when the recipe runs, i.e. AFTER Build/Prepare
	# has populated $(PKG_TARBALL_DIR), so a future fragment ships without a
	# recipe edit. If the directory ever goes missing/empty, install fails on the
	# literal pattern and takes the package build down, so this line can never
	# silently stage nothing.
	#
	# THIS FORM IS DELIBERATE — do not "improve" it into a shell for-loop.
	# The OpenWrt package path expands this install define MORE THAN ONCE, so a
	# shell variable written as $$name reaches the shell already partially eaten.
	# Measured on 2026-09-25 in the multi-arch SDK build for mips64_octeonplus:
	# a loop of the shape "for nft in .../*.nft ; do $(INSTALL_DATA) "$$nft" ...; done"
	# ran as `install -m0644 "ft" …` — $$nft became $nft on the first expansion
	# and then `$n` (empty) + `ft` on the next — and failed the build with
	# `install: cannot stat 'ft': No such file or directory`. The repo's own
	# convention for a loop in an install define is FOUR times the dollars
	# ($$$$$$$${var}, see utils/collectd/Makefile), which is exactly the
	# fragility a wildcard avoids: no shell variable, nothing to mis-expand.
	# test-pkg-tarball-parity.sh Gate H fails if that loop shape comes back.
	# Same shape as the man-page line below, which ships for every release.
	$(INSTALL_DATA) $(PKG_TARBALL_DIR)/packaging/files/etc/nftables.d/*.nft $(1)/etc/nftables.d/

	$(INSTALL_DIR) $(1)/usr/share/man/man8
	$(INSTALL_DATA) $(PKG_TARBALL_DIR)/packaging/files/man/man8/*.8 $(1)/usr/share/man/man8/

	$(INSTALL_DIR) $(1)/etc/hotplug.d/iface
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/etc/hotplug.d/iface/95-tollgate-restart $(1)/etc/hotplug.d/iface/

	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/usr/bin/check_package_path $(1)/usr/bin/
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/usr/bin/tollgate-apply-ssl $(1)/usr/bin/
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/usr/bin/tollgate-remove-ssl $(1)/usr/bin/

	$(INSTALL_DIR) $(1)/usr/local/bin
	$(INSTALL_BIN) $(PKG_TARBALL_DIR)/packaging/files/usr/local/bin/first-login-setup $(1)/usr/local/bin/

	$(INSTALL_DIR) $(1)/etc/tollgate/ecash

	$(INSTALL_DIR) $(1)/etc/tollgate/tollgate-captive-portal-site
	# The guest portal + admin SPAs are staged into files/ by scripts/build-portal-bundle.sh
	# (build-in-CI rule #335) and consumed by the $(CP) below. Nothing else is installed
	# here. This line used to install the module-owned welcome.html from the source
	# tarball, but module #517 DELETED that file (it was stale drift sitting next to a
	# regenerated bundle, and the pinned portal build never emitted it), so at pins >=
	# 42496214 (verified absent at a6eb12dc and 2796d96c too) the tarball does not ship it and an $(INSTALL_DATA) on that path fails the
	# package build outright. The pre-auth entry page is the portal's own splash.html,
	# which 90-tollgate-captive-portal-symlink points nodogsplash at. Do NOT re-add the
	# line and do NOT re-vendor a welcome.html copy: test-devendored.sh Gate D fails if
	# either comes back.
	$(CP) $(PKG_MAKEFILE_DIR)files/tollgate-captive-portal-site/. $(1)/etc/tollgate/tollgate-captive-portal-site/

	# Admin board (Preact SPA) served at the ROOT of the dedicated uhttpd
	# instance on :8090, from its brand webroot (/www/tollgate, or
	# /www/net4sats for net4sats builds); it talks to the tollgate ubus
	# object provided by the rpcd plugin below.
	$(INSTALL_DIR) $(1)/www/tollgate
	$(CP) $(PKG_MAKEFILE_DIR)files/tollgate-admin/. $(1)/www/tollgate/

	$(INSTALL_DIR) $(1)/usr/libexec/rpcd
	$(INSTALL_BIN) $(PKG_MAKEFILE_DIR)files/rpcd/tollgate $(1)/usr/libexec/rpcd/tollgate

	$(INSTALL_DIR) $(1)/usr/share/rpcd/acl.d
	$(INSTALL_CONF) $(PKG_MAKEFILE_DIR)files/rpcd/tollgate_acl.json $(1)/usr/share/rpcd/acl.d/tollgate.json

	# GATE-LAST: the vendored source file keeps its name
	# (files/uci-defaults/92-tollgate-admin-setup -- the drift guard and
	# .github/scripts/check-vendor-drift.sh key on that path, so it must NOT be
	# renamed), but it is INSTALLED as 999-tollgate-admin-setup. uci-defaults
	# run in numeric order at boot, so installing the fail-closed admin gate as
	# 92 made it run BEFORE 99-tollgate-setup (the credential script) and fail
	# closed on a fresh flash, locking the operator out. 999 sorts after 99, so
	# the credential exists first and the gate runs LAST -- the same order the
	# postinst below uses, which means one writer wins in BOTH paths.
	$(INSTALL_BIN) $(PKG_MAKEFILE_DIR)files/uci-defaults/92-tollgate-admin-setup $(1)/etc/uci-defaults/999-tollgate-admin-setup
	# Substitute the BRAND webroot into the admin setup script (TollGate build ->
	# /www/tollgate). The script reads __ADMIN_HOME__ and must never guess the
	# brand by directory existence — a TollGate build must not serve a leftover
	# net4sats webroot (and vice versa). Path tracks the 999 install name above.
	$(SED) 's|__ADMIN_HOME__|/www/tollgate|g' $(1)/etc/uci-defaults/999-tollgate-admin-setup

	$(INSTALL_DIR) $(1)/etc/crontabs

	$(INSTALL_DIR) $(1)/lib/upgrade/keep.d
	$(INSTALL_DATA) $(PKG_TARBALL_DIR)/packaging/files/lib/upgrade/keep.d/tollgate $(1)/lib/upgrade/keep.d/
endef

$(eval $(call BuildPackage,tollgate-wrt))
