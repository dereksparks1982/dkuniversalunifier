# Original Logitech Unifying Software parity gate

References:
- https://support.logi.com/hc/en-001/articles/360023400913-Connecting-a-second-Unifying-device-to-a-Unifying-receiver
- https://support.logi.com/hc/en-150/articles/360023181754-Unpair-a-mouse-or-keyboard-from-the-Unifying-receiver
- https://support.logi.com/hc/en-001/articles/5470036605975-Unifying-Receiver-Software-Pairing-and-Troubleshooting

Status as of v0.2.4 (source implementation is not proof of hardware success):
- Linux c52b discovery, multiple receivers, device inventory: observed in v0.2.0.
- CLI pairing: user reported success moving K400 Plus onto M510 receiver. Preserve that working configuration; no local update requested.
- Classic wizard, selected receiver, preparation, pairing lock, device test, retry, Finish, Pair Another Device: implemented; full GUI sequence unverified.
- Advanced receiver/device tree, pair entry, guarded individual removal and verification: implemented; new writes unverified.
- Six-slot capacity: known for c52b/c532. Validate full receiver and offline devices; reported inventory count is not authoritative free-slot capacity.
- Firmware/version details, hardware identity, remaining slot accuracy: gaps.
- Permission setup: Linux scoped udev helper and explicit GUI entry; hardware acceptance and installer pending.
- Standalone distribution: native Windows/Linux/macOS packaging and one universal archive assembler implemented; actual binaries, extraction, offline runtime and fresh-system acceptance pending.
- Windows and macOS compile and hardware validation: pending.
- Firmware flashing is a separate scope (Logitech's Firmware Update Tool); no firmware modifications by default.

Do not mark Unifying parity complete until a real device matrix validates pairing, retry, cancellation, full receiver, unpairing without affecting other slots, offline inventory and a standalone install on target OSes. The broader Bolt, Nano, LIGHTSPEED, Dell and other brand roadmap is separate.
