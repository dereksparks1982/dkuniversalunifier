# Logitech Unifying feature completion and acceptance

v0.3.9 source status. Feature implementation and physical acceptance are separate milestones.

| Feature | Source | Physical evidence |
|---|---|---|
| Discovery, receiver selection, multiple receivers | Implemented | v0.2.0 Linux discovery observed |
| Classic pair, switch-on prompt, retry, cancel, test, finish | Implemented | v0.2.0 CLI pairing reported; GUI workflow pending |
| Advanced tree, firmware, capacity, slot identities | Implemented | new register reads pending |
| Online device removal | Implemented | pending |
| Offline device removal in Advanced | Implemented in v0.3.8 | pending |
| Direct pairing selection from Advanced | Implemented in v0.3.8 | pending |
| Health diagnostics and connection monitoring | Implemented | pending |
| Native standalone packaging | Implemented | v0.3.3 Linux build passed; latest builds pending |
| Native application icons / desktop polish | Implemented | native build pending |

Offline removal uses the existing stored-record command with receiver UID, slot, WPID and stored serial. It does not require a live device if the receiver supplies a complete identity. Before writing, the backend checks two consistent stored snapshots under a receiver lock, then verifies the other identities after removal. The GUI falls back to the existing online removal path if a stored identity is unavailable. Ambiguous receiver or device identities are not treated as a unique target. No automatic removal or retries. This is an implemented feature, not a claim of physical validation.

Pair from Advanced preselects the selected receiver after a fresh scan, without starting a pairing session automatically. User confirmation remains required.

References: Logitech original Unifying software setup and unpairing documentation; pinned OpenLogi source; Logitech HID++ 1.0 public excerpt. Previous source milestones remain recorded in Git history and ROADMAP.md. Firmware programming is a separate project track. Complete Unifying feature development and native packaging polish before further protocol expansion; hardware testing may occur later.

All original Unifying wizard and Advanced feature paths are implemented in source as of v0.3.9. Remaining work is native package verification, fixes revealed by testing and physical acceptance, not new Unifying feature scope. Windows native tester package is the immediate next priority, before expanding Bolt. Windows executable version metadata and original icon, macOS bundle icon, and PNG asset are generated at build time from DK artwork. Pillow is a build-only dependency, not a runtime requirement.
