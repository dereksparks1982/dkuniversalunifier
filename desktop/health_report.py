"""Local, privacy-minimized read-only receiver report."""
from receiver_model import slot_summary, battery_label, measured_summary

def build_health_report(inventory, version, os_name, arch):
    lines = ["DK Universal Unifier | Receiver health report",
             "Engine: " + version, "Platform: " + os_name + " / " + arch,
             "Snapshot only; no hardware writes, no network requests.",
             "Offline means unreachable at the time of reading, not necessarily faulty.",
             "Receiver serials, unit IDs, raw data and account information are omitted.",
             ""]
    if not inventory:
        lines.append("No devices were reported. Check receiver access and connection.")
    for index, group in enumerate(inventory, 1):
        r = group.get("receiver") or {}
        devices = group.get("paired") or []
        vendor, product = r.get("vendor_id",0), r.get("product_id",0)
        lines.append("Group %d | USB %04X:%04X" % (index,vendor,product))
        if vendor == 0x046d and product in (0xc52b,0xc532,0xc548):
            measured = r.get("dk_status")
            lines.append("  " + (measured_summary(measured) if measured else slot_summary(product,devices)))
        else:
            lines.append("  Reported entries: %d; receiver capacity not established" % len(devices))
        for d in sorted(devices,key=lambda d:d.get("slot",0) if type(d.get("slot")) is int else 0):
            # Do not copy arbitrary device-provided names or full metadata to an export.
            kind = d.get("kind")
            kind = kind if kind in ("keyboard","mouse","numpad","trackball","touchpad","headset","unknown") else "unknown"
            slot = d.get("slot") if type(d.get("slot")) is int else "?"
            wpid = d.get("wpid")
            battery = d.get("battery") or {}
            percentage = battery.get("percentage")
            level = battery.get("level")
            safe_battery = {"percentage": percentage if type(percentage) in (int,float) else None,
                            "level":level if level in ("full","good","low","critical","unknown") else None}
            lines.append("  Slot %s | %s | %s | WPID %s | Battery %s" %
                         (slot,kind,"stored record; live status unknown" if d.get("stored_only") else "online" if d.get("online") is True else "offline / unreachable",
                          "%04X" % wpid if type(wpid) is int else "unknown",battery_label({"battery":safe_battery})))
        lines.append("")
    lines.append("Reported capacity is model-specific; available slots are estimates unless verified by the receiver.")
    lines.append("Firmware may be read in Advanced; radio signal testing is not included in this report.")
    return "\n".join(lines) + "\n"
