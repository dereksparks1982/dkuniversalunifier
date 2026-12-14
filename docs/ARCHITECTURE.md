# Architecture

Standalone classic Tk GUI (prototype) and Media Window Toolbox (planned) both call the same DK engine. The CLI emits JSON receiver and inventory lists and newline-delimited pairing events; the GUI runs it as a child process and requests cancellation by closing stdin. The core must never depend on a media player or GUI.

Vendor adapters: Logitech HID++ first, then Dell and others. The pinned OpenLogi HID backend supplies Logitech discovery; its device layer now supplies guarded Unifying pairing, with explicit receiver UID and cooperative cancellation. Unpairing is explicitly confirmed, rechecks receiver and device identity, and re-enumerates slots after the request; physical validation remains pending. Do not ship OpenLogi GUI, agent, update system, brand assets or input interception features. No Solaar runtime dependency.

Native platforms: Linux hidraw via upstream backend, Windows HID and macOS IOKit through upstream. FreeBSD, other BSDs, Android, ChromeOS and iOS are research targets, not claims of parity. The initial UI uses Tk with a classic wizard layout; standalone packaging and native OS acceptance remain pending.

Security: explicit receiver UID and product selection, no automatic pairing, confirmed unpairing, timeouts/cancel, preserve existing pairings, no root GUI, narrowly scoped Linux permissions, no arbitrary raw HID command entry. Hardware errors must be surfaced accurately. Audit transitive dependencies and license notices before distribution. Source-build downloads are acceptable during development only; releases must run offline and self-contained within OS system-library constraints.
