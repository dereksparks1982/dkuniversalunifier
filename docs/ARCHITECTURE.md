# Architecture

Standalone GUI (planned) and Media Window Toolbox (planned) both call the same DK engine. The CLI is the first consumer and emits a JSON receiver list. The core must never depend on a media player or GUI.

Vendor adapters: Logitech HID++ first, then Dell and others. The pinned OpenLogi HID backend supplies Logitech discovery; its device layer exposes pairing and unpairing APIs for a future guarded session. Do not ship OpenLogi GUI, agent, update system, brand assets or input interception features. No Solaar runtime dependency.

Native platforms: Linux hidraw via upstream backend, Windows HID and macOS IOKit through upstream. FreeBSD, other BSDs, Android, ChromeOS and iOS are research targets, not claims of parity. UI technology to be selected after core validation.

Security: explicit receiver UID and product selection, no automatic pairing, confirmed unpairing, timeouts/cancel, preserve existing pairings, no root GUI, narrowly scoped Linux permissions, no arbitrary raw HID command entry. Hardware errors must be surfaced accurately. Audit transitive dependencies and license notices before distribution. Source-build downloads are acceptable during development only; releases must run offline and self-contained within OS system-library constraints.
