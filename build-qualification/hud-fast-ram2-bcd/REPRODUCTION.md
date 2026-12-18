# Reproduce HUD_FAST_RAM2_BCD without changing product files

Clone this isolated branch. Obtain the exact Drive LANE archive, kit, X11 helper and candidate listed in QUALIFICATION_REPORT.md. Verify SHA-256 and unpack archives into a new workspace.

The native local-3135 profile is unchanged. The included restore_qualified_tools.sh provides its pinned paths and bytes in a private Linux namespace without writing system files. It requires a Debian-compatible x86-64 host where unprivileged user/mount namespaces are supported and CPython 3.13 standard libraries are available at /usr/lib/python3.13. On a host already providing the pinned paths and versions, run directly. For a restored environment, create this launcher with paths appropriate to your checkout and already hash-verified input:

    #!/bin/bash
    exec bash "$CHECKOUT/build-qualification/hud-fast-ram2-bcd/restore_qualified_tools.sh" "$WORK" "$LANE" "$@"

Pass CHECKOUT, WORK and LANE in its environment, or replace them with absolute paths. Make it executable. Obtain fresh actual SMOKE_PASS using the official X11 helper:

    "$WORK/qualified-exec.sh" /usr/bin/env PATH="$WORK/hostbin:$PATH" XDG_CONFIG_HOME="$WORK/xdg/config" XDG_DATA_HOME="$WORK/xdg/data" XDG_CACHE_HOME="$WORK/xdg/cache" bash "$X11_HELPER" "$KIT" "$WORK/smoke-fresh"

Use working native Xvfb/ImageMagick, or the included native Xorg dummy adapter tested here: save x11_host_compat.sh as executable hostbin/xvfb-run in your work area. It needs Xorg dummy, xauth, xdpyinfo and a working X11 ImageMagick; it provides a local authenticated display without modifying the toolchain or its test. Create writable XDG paths as necessary.

From the checkout, build with fresh destinations and validate through the public entry point:

    "$WORK/qualified-exec.sh" /opt/pyvenv/bin/python tools/build_hud_fast_ram2_bcd.py build "$LANE/upstream" "$LANE/candidate" "$KIT/bin/dasm" "$WORK/first"
    "$WORK/qualified-exec.sh" /opt/pyvenv/bin/python tools/build_hud_fast_ram2_bcd.py build "$LANE/upstream" "$LANE/candidate" "$KIT/bin/dasm" "$WORK/second"
    python3 tools/build_hud_fast_ram2_bcd.py verify "$LANE/upstream" "$LANE/candidate" "$WORK/first"
    python3 tools/build_hud_fast_ram2_bcd.py verify "$LANE/upstream" "$LANE/candidate" "$WORK/second"
    python3 build-qualification/hud-fast-ram2-bcd/qualification_tests.py "$LANE/upstream" "$LANE/candidate" "$WORK/first" "$WORK/second" "$KIT/bin/dasm" "$WORK/tests.json" --qualified-launcher "$WORK/qualified-exec.sh"

Verify the ZIP with unzip -tq and run sha256sum -c SHA256SUMS.txt in its extracted root. Independently validate the two included native artifact trees using the original LANE artifacts. A valid ZIP/manifest alone is not native provenance. Independent VERIFICATION, physical acceptance and any adoption, merge or release remain separate.
