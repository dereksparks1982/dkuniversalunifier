# Firmware Centre and CrossLink — v0.3.3

Read-only inspection is now available in Advanced. Existing receiver-status observations are presented separately from inferred chipset and signature policy. Known family thresholds are based on the pinned fwupd Logitech HID++ plugin's published behavior; DK has not validated that the HID++ selector 4 response equals the plugin's USB/config-derived bootloader version. Unknown remains unknown. Even an older unsigned-payload candidate is never permission to flash.

Upstream reference checkout: vendor/fwupd, pinned d6f859f12d89e3d6ca7550c2600d6efd47a2b69f. It is a source reference only, not linked, packaged, installed, or executed by DK. The Logitech HID++ plugin files examined declare LGPL-2.1-or-later. Preserve all file-specific upstream notices and obligations; audit the full dependency tree before integrating or distributing any binaries. No change to upstream rights. No custom firmware or manufacturer image included.

Next: evaluate isolated, explicitly invoked firmware backend for supported platforms, verify chipset/revision and version on spare hardware, validate recovery and supported programming paths. CrossLink covers both Logitech peripherals on third-party receivers and other brands on compatible Logitech receivers. Authentication and encryption must remain intact. No guaranteed conversion.

Standalone application remains independent; future Media Window toolkit uses the same engine and a versioned interface, not a duplicated fork. No service, network access, local installation update or physical receiver change in this build.
