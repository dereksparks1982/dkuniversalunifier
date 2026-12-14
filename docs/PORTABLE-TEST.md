# DK Universal Unifier portable test build

Experimental build, not yet a supported public release. Extract the entire archive; do not move the GUI executable out of its folder.

Windows: double-click DKUniversalUnifier.exe. No installed Python or Rust should be needed. Do not run as administrator for ordinary pairing. Close Logitech Options+ or competing receiver management utilities if they hold the receiver; no need to uninstall them.

Linux: open DKUniversalUnifier or Launch-DK-Unifier.sh. If the OS denies receiver access, select Enable Receiver Access or run sh packaging/linux/enable-receiver-access.sh explicitly. Reconnect the receiver. Do not run the GUI as root.

Read-only first: open Advanced; check that receiver names and devices are correct. Try pairing only a spare compatible device. Keep a backup input device available before testing removal. Confirm existing devices still work. Do not disturb a working receiver configuration solely for a test.

Report OS version, CPU architecture, application version, receiver model, operation and exact error. Do not include personal serial numbers in public reports.

The archive includes the native DK engine and frozen Python/Tk GUI. It does not include the upstream OpenLogi app, vendor updater or mandatory agent. Linux system library compatibility and Windows native runtime dependencies still require a clean-machine test. No automatic updates.
