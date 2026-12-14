# Original Logitech Unifying Software parity gate

References:
- https://support.logi.com/hc/en-001/articles/360023400913-Connecting-a-second-Unifying-device-to-a-Unifying-receiver
- https://support.logi.com/hc/en-150/articles/360023181754-Unpair-a-mouse-or-keyboard-from-the-Unifying-receiver
- https://support.logi.com/hc/en-001/articles/5470036605975-Unifying-Receiver-Software-Pairing-and-Troubleshooting

Status as of v0.3.1 (source implementation is not proof of hardware success):
- Linux c52b discovery, multiple receivers, device inventory: observed in v0.2.0.
- CLI pairing: user reported success moving K400 Plus onto M510 receiver. Preserve that working configuration; no local update requested.
- Classic wizard, selected receiver, preparation, pairing lock, device test, retry, Finish, Pair Another Device: implemented; full GUI sequence unverified.
- Advanced receiver/device tree, pair entry, guarded individual removal and verification: implemented; new writes unverified.
- Six-slot capacity for c52b/c532 is exposed by the core; positively observed full receivers are rejected before pairing. Offline reported slots count toward occupancy. Unreported slots are not claimed to be empty; displayed free slots are an upper bound. Physical validation remains pending.
- Advanced inventory now displays USB ID, WPID, optional unit/serial identity, slot and online/offline state. Firmware register readout and authoritative free-slot counts remain gaps. Offline unpair remains disabled until identity can be verified. Post-unpair verification compares other devices' previously known identities rather than only slot numbers.
- Permission setup: Linux scoped udev helper and explicit GUI entry; hardware acceptance and installer pending.
- Standalone distribution: native Windows/Linux/macOS packaging and one universal archive assembler implemented; actual binaries, extraction, offline runtime and fresh-system acceptance pending.
- Windows and macOS compile and hardware validation: pending.
- Firmware flashing is a separate scope (Logitech's Firmware Update Tool); no firmware modifications by default.

Do not mark Unifying parity complete until a real device matrix validates pairing, retry, cancellation, full receiver, unpairing without affecting other slots, offline inventory and a standalone install on target OSes. The broader Bolt, Nano, LIGHTSPEED, Dell and other brand roadmap is separate.

Beyond parity: privacy-minimized local health report (copy/save explicitly; no upload), ambiguity guards and full-receiver selection prevention. Source implementation pending verification; the report is a snapshot, not a firmware or RF health test.

Native status path: `receiver-status` reads original c52b/c532 receiver identity, pairing count, reported capacity, documented slot metadata and optional firmware/bootloader version under the upstream register lock. GUI uses confirmed count when available, otherwise estimates; only complete stable slot snapshots supplement absent live inventory. Stored-only slots are not eligible for unpairing. Firmware reads do not flash or update anything. Source and parser tests are new; actual register responses, compilation and OS validation still pending.

Pairing now checks persistent receiver count before lock opening and after a confirmed pairing event; a mismatch or unavailable count is reported separately, not treated as a failed pairing notification. Unpair requires a readable count and a complete unique live inventory before removal, then a one-slot count decrease and preservation of the other previously observed identities. Offline-only records remain ineligible for removal. These changes are uncompiled and untested on hardware. Count change corroborates but does not prove the exact physical identity of the new peripheral. No automatic retry or removal.

Advanced mode now offers optional connection monitoring via enumeration-only `usb-presence`. The inventory records a baseline before and after its reads; differing or unavailable baselines disable removal until a successful refresh. The monitor detects changed HID node identities (not radio liveness or battery changes), runs only while enabled on Advanced, and does not open receiver channels. Connection node identities remain in process memory. A foreground pairing/removal operation still rechecks receiver identity and count independently. Native compilation and physical tests remain pending. Native packaging now runs all workspace and packaging tests, including CLI register parser tests, before packaging.

Extended pairing records now expose stored serial numbers. Experimental `unpair-stored` requires explicit experimental and confirmation flags, exact receiver/slot/WPID/serial, two matching complete stored snapshots, a strict node lock spanning the operation, and exact preservation of every other stored identity. No GUI removal of offline-only records yet; no hardware validation or compilation performed. The read and removal layouts follow Logitech's public HID++ 1.0 excerpt sections 4.3 and 4.5.2. Linux optional desktop entry helper and original SVG icon included; Windows/macOS executable icon embedding remains pending.

Experimental Bolt development begins separately in v0.3.1. Unifying remains the default. No change to the Unifying hardware acceptance gate.
