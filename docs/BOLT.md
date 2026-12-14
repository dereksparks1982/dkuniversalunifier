# Bolt protocol development

v0.3.1 introduces an opt-in experimental c548 Bolt session. Uses the same pinned OpenLogi revision 6b64b209868fa2aa52d3ecbf0236407bdbd591f2 and its pairing API, not a new agent or vendor application. UI is original DK wizard. No pairing with Unifying devices through Bolt. No firmware writes.

- Verify one receiver by exact UID and PID and Bolt protocol.
- Discover devices, assign ephemeral numeric session IDs, select explicitly; never automatically pair the first result.
- Relay upstream keyboard six-digit passkey or ten-click pointer challenge; user authenticates on the new peripheral. Passkeys shown only in the current session, not written to persistent logs or reports.
- Cancel on stdin EOF or explicit cancel, with upstream phase cleanup and restore of original notification flags.
- Receiver paired event is not equivalent to independent persistent inventory verification. User device test follows.
- Linux access helper includes c548 only in addition to previous c52b/c532. Explicit admin operation only.

Developer CLI: pair-bolt <decimal-pid> <uid> --experimental --confirm. Keep stdin open, read discovery events and write select <session-id> or cancel. The stdout protocol is JSON lines. No raw Bluetooth address exposed in the GUI. Bolt unpair, persistent count/slot verification, firmware information and further models remain pending. Full Rust compilation, OS packaging and hardware tests have not been performed. Do not use experimental pairing on the only working keyboard/mouse. No change to local installation or release.

## v0.3.6 persistent status
Original c548 Bolt receiver status now uses pinned upstream read-only count, UID and stored slot/codename API. A stable count and unique nonblank unit identifiers are required before supplementing the visible inventory; unit identifiers are not exported by the new status path. Pairing preflight rejects a positively full receiver; a successful pairing event is corroborated by a count increase when readable. Count corroboration does not prove identity. No new removal, notification writes or firmware programming. Native compilation and physical Bolt tests pending. Unifying status reads are retained if the bounded Bolt scan fails. Capacity of six is a model-specific upstream specification, not measured from hardware.
