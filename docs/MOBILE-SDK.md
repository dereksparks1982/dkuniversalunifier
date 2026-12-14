# Mobile SDK and independent distribution

Android is the primary mobile target; iOS is secondary. No app-store dependency, vendor accounts or automatic updates. Desktop Unifying parity takes priority.

Android: future USB Host transport via user-granted USB device access, Kotlin/Java-facing AAR SDK and independently sideloadable APK. Reuse the host-independent Rust protocol/core through a narrow native bridge. Do not require root for normal operations if Android exposes the required USB interface. USB HID interfaces may be claimed by the OS; detect and explain unavailable access instead of silently detaching an active input device. Target ARM64 first, x86-64 as an emulator/development target. No claims of real hardware support until USB OTG testing succeeds.

iOS: future XCFramework SDK and IPA for legitimate supported installation/signing paths, optional jailbreak-specific package only if a real transport is feasible. Using a paired keyboard/mouse on iOS is not evidence that an app can access the receiver's management HID interface. Do not require the developer to jailbreak their personal phone. No iOS access bypass or jailbreak code is implemented here. macOS build/signing environment and hardware access validation remain prerequisites.

Shared interface contract: enumerate transport candidates; obtain explicit user authorization; open the identified receiver; read capacity/paired count/identity; pair or remove only after confirmation; close safely. Separate platform adapters from common protocol semantics. All supported platforms share one version and source revision; mobile SDKs and packages join the universal distribution only when actual native builds and verification exist.

Current state: design only; neither mobile adapter nor SDK or APK/IPA has been built. No operating system support percentage should increase solely because this design exists.
