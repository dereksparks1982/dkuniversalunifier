# DK Universal Unifier
By DK Softworks. A universal, cross-platform wireless receiver manager for pairing, unpairing and configuring mice, keyboards and other wireless peripherals across multiple manufacturers and operating systems.

Version **0.4.2** — classic pairing wizard development build; not a hardware-validated release.

Standalone first; DK Arsenal within DK Media Window will consume the same engine. No vendor application, account, telemetry, forced update or mandatory background service.

The classic wizard supports explicit failed-device-test retry, pairing another device, and Advanced pairing entry. See [Unifying parity checklist](docs/UNIFYING-PARITY.md).

Advanced mode also offers a local receiver health report with serials and raw metadata omitted by default. No upload or telemetry.

Native receiver status reads real pairing counts, stored slot metadata and optional firmware/bootloader information on original Unifying receivers; hardware acceptance pending.

Pairing now corroborates the receiver event with a persistent count change when available. Unpairing requires a complete preflight and count verification; hardware acceptance pending. See [mobile SDK architecture](docs/MOBILE-SDK.md) for Android-first independent distribution.

Advanced mode can optionally monitor receiver USB connections while the page is open. A changed or unreadable connection snapshot disables removal until refreshed. No background service, device opening or pairing writes from the monitor.

Stored device serials are now read from extended pairing records. A strictly guarded experimental CLI removal path is available for hardware validation only; Advanced GUI removal now supports complete stored identities, including offline devices. Linux portable bundles include an original SVG icon and explicit per-user menu registration helper (Python build/runtime tool needed for this helper; optional, not required to launch).

Experimental Bolt pairing uses the same standalone engine, with explicit nearby-device selection and keyboard or pointer authentication. No automatic device selection. See [Bolt development](docs/BOLT.md).

Windows hardware testers: use the experimental Windows x64 ZIP from GitHub Releases only after the native build succeeds. Extract all files; open DKUniversalUnifier.exe. The completed distribution remains a single universal archive.

Advanced now includes a read-only [Firmware Centre](docs/FIRMWARE-CENTRE.md). It reports inferred compatibility without authorizing any firmware write. A pinned fwupd reference checkout is optional for developers.

Firmware Centre accepts existing fwupd diagnostic JSON exports without launching fwupd. See [DK Arsenal discovery contract](docs/ARSENAL.md).

Experimental Bolt status now includes persistent count and stored device records, with conservative post-pair count verification. No new removal path. Hardware validation pending.

Unifying feature scope is implemented in source; Windows native test ZIP and the same-version universal v0.3.9 archive have been published; physical validation remains outstanding. Native icons and version metadata are generated at build time.

[DK Universal Builder](docs/UNIVERSAL-BUILDER.md) is the new Linux-first offline source compilation path. The source implementation is present; bundled toolchain production and validation remain pending.

Firmware Centre now includes a Firmware Workbench for binary/Intel HEX inspection, byte edits, original-image backups, generic 8051 C compilation with a selected SDCC executable, and simulated flash/restore verification. No actual receiver flashing or CrossLink conversion is implemented yet.

The Firmware Workbench now provides experimental physical USB DFU readback through an explicitly selected local dfu-util executable, two matching uploads, integrity-checked local backup files, BIN export and edited-image comparison. No Logitech-specific readout or actual firmware flashing yet.

## Developer entry points
- `dkunifier capabilities` — versioned, hardware-free Arsenal discovery JSON.
- `cargo run -p dk-unifier-cli -- usb-presence` — enumerate receiver HID nodes without opening them; local node identities are not included in health exports.
- `cargo run -p dk-unifier-cli -- receiver-status` — inspect original Unifying receiver registers; no pairing writes.
- Universal distribution: [build instructions](docs/PACKAGING.md). One archive assembled from same-version native Windows, Linux and macOS stages. v0.3.9 universal archive published.
- On Linux, if access is denied, run `sh packaging/linux/enable-receiver-access.sh` once as your regular user.
- GUI helper tests: `python3 -m unittest discover -s desktop -p 'test_*.py'`.
- [Hardware test log](docs/HARDWARE-RESULTS.md).
- Build the engine: `cargo build -p dk-unifier-cli`.
- Launch the classic wizard: `python3 desktop/unifier.py` (Python with Tk required).
- Advanced mode reads live inventory, exposes USB and wireless product IDs, retains offline slots, reports model-specific capacity conservatively and offers confirmed removal of an identified online or stored Unifying device. Original c548 Bolt pairing is available only through explicit experimental opt-in; Bolt removal remains disabled. New removal code is untested on hardware.
- [Classic interface design](docs/DESIGN.md).
- `cargo test --workspace` — core model tests.
- `cargo run -p dk-unifier-cli -- list` — native receiver discovery (requires Rust 1.99 and native platform build prerequisites; previously verified on Ubuntu with two Unifying receivers).
- `cargo run -p dk-unifier-cli -- --version` — version.
- `git submodule update --init vendor/openlogi` — optional upstream reference checkout if available; the build uses a pinned Cargo dependency instead.

See [roadmap](docs/ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [hardware acceptance](docs/HARDWARE-TESTS.md) and [third-party notices](third_party/README.md).
