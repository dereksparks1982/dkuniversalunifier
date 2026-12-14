# Hardware test log

2026-12-14, Ubuntu Surface Pro 8, v0.2.0. User-reported local compilation and GUI launch; scoped udev rule enabled access. CLI listed two c52b Unifying receivers, enumerated an online K400 Plus and an online M510 on separate receivers. GUI pairing timed out; user subsequently reported successful CLI pairing. Post-pair inventory and GUI acceptance are still pending. No unpairing test yet.

v0.2.1 introduces a preparation screen, inventory-enriched selection, approximate 30-second countdown after the upstream search event, clearer errors, explicit Linux permission setup, and guarded unpairing for online identified devices on c52b/c532. New code requires local compilation and hardware tests. Do not unpair a working keyboard/mouse just to test unless a backup input device is available and the user explicitly chooses it.
