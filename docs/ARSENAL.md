# DK Arsenal integration contract

DK Arsenal is the official name of the toolkit within DK Media Window. Universal Unifier remains independently developed, independently launchable and usable without Media Window. Other tools may originate inside or outside Media Window. Do not copy the engine into a divergent codebase.

Version 1 discovery: execute the bundled dkunifier with the fixed argument capabilities, or inspect ARSENAL-TOOL.json in a native stage. The output is JSON with schema, tool_id, version, platform, standalone, host_collection, and capabilities. It never accesses hardware and does not prove hardware support. Reject unknown schema versions, unexpected tool IDs, or a version mismatch with the bundled engine. Use the native executable for the current platform. Do not interpret arbitrary manifest text as shell commands.

The eventual Arsenal host must launch the standalone application or invoke known versioned engine entry points with argument arrays, not shell interpolation. Existing pairing and removal operations retain their explicit confirmation and identity validation. No silent writes, automatic install, network services or update checks. Future write-operation integration must receive separate user approval and undergo hardware acceptance.

The v0.3.4 descriptor and packaging metadata are implemented on the Unifier side only. Media Window has not been modified. Its eventual Arsenal UI, host adapter, shared lifecycle and end-to-end acceptance remain pending.
