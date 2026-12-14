# Third-party provenance

OpenLogi: https://github.com/AprilNEA/OpenLogi
Pinned upstream revision: 6b64b209868fa2aa52d3ecbf0236407bdbd591f2
Relevant crates: openlogi-hid, openlogi-device, openlogi-hidpp and their required dependencies.
OpenLogi code: MIT OR Apache-2.0; HID++ crate: 0BSD, originally Lukas Schulte Pelkum. Exact upstream license texts are preserved here. OpenLogi acknowledges Solaar as a protocol research source; no Solaar runtime is planned. Do not use OpenLogi logos, icons or other restricted brand assets.

The Cargo dependency resolves upstream source at build time; this is not a copy of the complete OpenLogi application or a vendored dependency closure. Optional upstream gitlink is for reference, not runtime. Audit the actual resolved graph and any upstream file-specific notices before shipping. The DK project’s own license has not yet been selected by its owner.

fwupd: https://github.com/fwupd/fwupd at d6f859f12d89e3d6ca7550c2600d6efd47a2b69f, optional source-reference gitlink only. Logitech HID++ plugin source declares LGPL-2.1-or-later; no code or runtime from fwupd is distributed in this build. Full per-file license and dependency audit required before integration. See docs/FIRMWARE-CENTRE.md.
