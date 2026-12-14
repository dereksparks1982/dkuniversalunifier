# Acceptance checklist

Unverified until executed on actual hardware. Linux first.

- Discovery: no receiver, one receiver, multiple receivers, unplug during scan, denied permissions, sleeping devices.
- Logitech Unifying c52b/c532: list actual slots, pair known compatible mouse/keyboard, cancel and timeout, full receiver, unplug during operation, preserve old pairings.
- Unpair only explicitly selected slot, verify remaining devices and warn before removing sole input device.
- Bolt: separate discovery and authentication workflow, never silently downgrade.
- Windows and macOS: repeat the same tests on native hardware; confirm permissions and architecture support.
- Verify no mandatory daemon, network requests, vendor software, updates, or user accounts.
- Release gate: build and tests, dependency licenses, runtime package, physical results; never report an untested receiver as supported.
