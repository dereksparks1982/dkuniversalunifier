# Classic setup interface

Reference: original Logitech Unifying Software, not Logi Options+, Solaar or OpenLogi GUI. Use an independent DK visual identity: light neutral surfaces, thin orange rule, compact wizard, rectangular controls, Back / Next / Cancel / Finish, and an Advanced receiver tree with details. No vendor logo or copied artwork.

Standard workflow: welcome, select detected receiver, wait for confirmed open pairing lock, switch device off/on, test device, Finish. No simulated success. Cancellation asks the engine to close the pairing session rather than forcibly killing it. Advanced inventory offers explicitly confirmed unpairing only for identified, online Unifying devices; the engine rechecks slot identity and verifies the result. The new removal workflow is not yet hardware-tested. Preparation tells the user to power off before opening the pairing lock; the countdown starts only after the receiver reports searching.

The prototype uses Python Tk for a traditional cross-platform interface, with the same Rust CLI available to Media Window. Standalone binary packaging is a later acceptance gate; development requires Python/Tk and Rust. No updater, agent, account or internet requirement at runtime. No additional Media Window modifications.

The completed test step offers a retry for a device that does not work and a Pair Another Device option after successful user confirmation. A retry never silently unpairs a device. Advanced view provides a pairing entry point and battery labels without inventing percentages.
