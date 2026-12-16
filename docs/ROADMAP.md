# Roadmap

| Version | Deliverable |
| --- | --- |
| 0.1.0 | Shared core, pinned upstream receiver API, discovery CLI, project documentation |
| 0.2.0 | Classic wizard source, Unifying pairing session and read-only inventory; compilation and hardware acceptance pending |
| 0.2.1 | Receiver/device labels, preparation and countdown, explicit permission helper, guarded unpair implementation; compile and hardware acceptance pending |
| 0.2.2 | Classic test retry, pair another device, Advanced pairing, battery level fallback, parity checklist |
| 0.2.3 | Native Windows/Linux portable packaging source, frozen GUI engine lookup, permission setup entry, smoke test; archives not built yet |
| 0.2.4 | Universal archive assembly, native macOS app build path, per-target manifest and consistency checks; native builds pending |
| 0.2.5 | Model-specific capacity, full receiver preflight, detailed offline inventory, stronger post-unpair identity verification |
| 0.2.6 | Read-only local health reports, full-receiver GUI guard, ambiguous identity rejection and report privacy tests |
| 0.2.7 | Native receiver register status, firmware/bootloader reads, receiver-reported counts, stored offline identities, parser and merge tests |
| 0.2.8 | Selected-receiver persistent count verification, guarded unpair preflight and postflight, mobile SDK architecture |
| 0.2.9 | Foreground-only connection monitor, stale snapshot removal guard, complete workspace and packaging test gates |
| 0.3.0 | Stored serial identity, experimental guarded offline removal, original icon and optional Linux desktop entry |
| 0.3.1 | Experimental c548 Bolt discovery, explicit selection, keyboard/pointer authentication and scoped Linux access |
| 0.3.2 | Native build workflow for four desktop targets, Windows hardware tester prerelease, native binary format checks |
| 0.3.3 | Read-only Firmware Centre, pinned fwupd reference, repair native compilation import and retry packaging |
| 0.3.4 | DK Arsenal discovery contract, native capability manifest, offline fwupd diagnostics importer |
| 0.3.5 | Correct Windows packaging test host mismatch; retain Unix assembly verification and add Windows archive tests |
| 0.3.6 | Read-only Bolt stored inventory, capacity and count corroboration before/after pairing |
| 0.3.7 | Bolt health report and capacity regression alignment |
| 0.3.8 | Unifying offline GUI removal, selected receiver pairing, identity reconciliation and regression tests |
| 0.3.9 | Finish Unifying source feature scope with native icon/metadata; normalize Windows archive permissions across build hosts |
| 0.4.0 | Linux-first Universal Builder: native Compile launcher, offline vendored source compilation, graphical build and producer package assembly |
| 0.4.1 | Firmware Workbench: image editing, backup/export, C compiler adapter, simulated programming and restore |
| 0.4.2 | Experimental standard USB DFU physical readback, verified backup format, image comparison |
| 0.3.x | Polish classic GUI, accessibility, packaging and cross-platform testing |
| 0.4 | Battery and supported device settings |
| 0.5 | Bolt pairing acceptance, persistent inventory verification and guarded removal |
| 0.6 | Nano and LIGHTSPEED model-specific validation |
| 0.7 | Dell Universal and additional brand adapters |
| 0.8 | Windows/macOS validation, Android-first USB Host SDK, secondary iOS feasibility, BSD and Bluetooth |
| 0.9 | DK Arsenal integration in Media Window, signed standalone packaging, offline runtime |
| 1.0 | Verified supported hardware/platform matrix, release acceptance |

Implement feasible features without requiring physical testing before development. Distinguish implemented, experimental and hardware-verified combinations in documentation; do not claim verification without evidence. Different radio families cannot be made interoperable by software alone. One main branch; version each build. No automatic updates, accounts, telemetry, or mandatory background services.

## Firmware Centre and CrossLink (approved 2026-12-14)

Development order: finish Unifying feature work, then complete Windows native tester packaging before Bolt, Nano, LIGHTSPEED, Dell and additional protocols. Firmware Centre/CrossLink now prioritized before further protocol expansion; native packaging continues alongside. Initial target: spare Logitech Unifying C-U0007, actual chipset and bootloader to be confirmed by read-only inspection. Physical tests deferred until USB access is available. Never use the working keyboard/mouse receiver for experimental flashing.

| Phase | Acceptance gate |
| --- | --- |
| F1: Inventory | Read-only model, USB identity, firmware/bootloader, known chipset and signature policy. Distinguish observed facts from inferred compatibility; unknown is never treated as writable. |
| F2: Upstream integration | Evaluate existing tools before rewriting; use a separately invoked, explicitly requested fwupd backend on supported systems where available, with no automatic updates or service installation. Audit per-file and dependency licenses, pin approved revisions, preserve notices and source obligations before redistribution. |
| F3: Recovery | Validate exact hardware revision, firmware provenance and image compatibility; preserve pairing state where supported; demonstrate backup/restore or a verified recovery path on spare hardware before enabling programming. |
| F4: Reprogramming | Explicit opt-in for supported, documented writable receivers only; require unique target identity, verified image, recovery readiness, exclusive access and post-write validation. Never silently downgrade firmware or disable signature checks. |
| F5: CrossLink | Evaluate custom firmware for compatible radio hardware; verify authorized keyboard/mouse pairing, authentication, encryption and interoperability on owned lab devices. No claim of universal conversion. |
| F6: Restricted receivers | Research documented manufacturer-authorized update/recovery and development interfaces; keep unsupported or signature-restricted models read-only until an authorized compatible programming path is demonstrated. Preserve security protections and avoid testing on production receivers. |

Upstream candidates:
- https://github.com/fwupd/fwupd — existing Logitech HID++ firmware support, LGPL-2.1-or-later plugin; prefer optional separate integration over copying into the core. No new runtime dependency approved yet.
- https://github.com/ranma/nrf24lu1-dfu-bootloader — custom Nordic bootloader research; reported GPL-3.0, verify exact license and scope before any reuse. Do not import under existing permissive-dependency preference.
- https://github.com/AprilNEA/OpenLogi — retain existing pinned permissive HID/HID++ engine for read-only identification.
- https://github.com/Logitech/fw_updates — manufacturer firmware research; verify redistribution rights and authenticity per image.

Cross-platform: Linux first for firmware backend evaluation; Windows/macOS native equivalents only after backend and recovery validation. Android/iOS SDKs remain independent and must not imply raw firmware access. No app store requirement, no background services, no automatic updates, no unapproved third-party downloads at runtime.

Status: v0.3.3 adds read-only Firmware Centre presentation and a pinned upstream source reference; actual programming remains unavailable. Firmware version reads already exist in source but are not new hardware-validated functionality. No firmware backend, custom image, conversion, or flash capability added by this roadmap change.

## Universal Builder priority
Linux first, Windows second, macOS third. Build the portable toolchain and disconnected acceptance before calling it self-contained. Firmware Centre/CrossLink work can proceed alongside Builder development. Existing native downloadable packages remain available.
