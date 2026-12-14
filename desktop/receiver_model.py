"""Pure receiver presentation helpers; no hardware writes."""

def device_label(device):
    return device.get("codename") or "Device in slot %s" % device.get("slot", "?")

def receiver_choices(receivers, inventory):
    result = []
    identities = {}
    for r in receivers:
        uid = r.get("uid")
        if isinstance(uid, str) and uid.strip():
            key = uid.strip().casefold()
            identities[key] = identities.get(key, 0) + 1
    for r in receivers:
        if r.get("protocol") != "logitech_unifying" or not isinstance(r.get("uid"), str) or not r["uid"].strip():
            continue
        if identities[r["uid"].strip().casefold()] != 1:
            continue
        matches = [g for g in (inventory or []) if g.get("receiver", {}).get("unique_id") == r["uid"] and g.get("receiver", {}).get("product_id") == r["product_id"]]
        full = False
        if len(matches) == 1:
            devices = matches[0].get("paired", [])
            full = r["product_id"] in (0xc52b, 0xc532) and set(range(1, 7)).issubset({d["slot"] for d in devices if type(d.get("slot")) is int})
            names = ", ".join(device_label(d) for d in devices) or "No devices reported"
            summary = slot_summary(r["product_id"], devices)
        else:
            names, summary = "Device list unavailable", "Slots unknown"
        result.append(dict(r, full=full, label="%s | %s | %s" % (names, r["uid"], summary)))
    return result

def pairing_message(error):
    e = error.lower()
    if "permission denied" in e or "os error 13" in e:
        return "This computer has not granted access to the receiver. On Linux, choose Enable Receiver Access or run the included permission helper, then reconnect the receiver and retry. Do not run the wizard as root."
    if "pairing error 0x06" in e:
        return "The receiver reported a connection sequence timeout. Keep the device close and retry."
    if "timed out" in e or "pairing error 0x01" in e:
        return "The receiver did not confirm a new pairing. Switch the device off, disconnect its old receiver if moving it, and retry. Wait for the instruction to switch it on. Check Advanced before repeating a pairing."
    if "pairing error 0x02" in e:
        return "The receiver reported an unsupported device. Check the wireless protocol and device model."
    if "pairing error 0x03" in e or "no free pairing slot" in e:
        return "The receiver reports no available pairing capacity. Check Advanced. No existing device will be removed automatically."
    if "cancelled" in e or "canceled" in e:
        return "Pairing was cancelled. Check Advanced if you are unsure whether a device connected."
    return error

def battery_label(device):
    battery = device.get("battery") or {}
    percentage = battery.get("percentage")
    if isinstance(percentage, (int, float)) and not isinstance(percentage, bool) and 0 <= percentage <= 100:
        return "%s%%" % percentage
    level = battery.get("level")
    if isinstance(level, str) and level.lower() not in ("unknown", ""):
        return level.replace("_", " ").capitalize()
    return "Unavailable"

def slot_summary(product, devices):
    slots = {d.get("slot") for d in devices if type(d.get("slot")) is int and d["slot"] > 0}
    if product not in (0xc52b, 0xc532):
        return "%d reported; capacity unknown" % len(slots)
    occupied = len(slots.intersection(range(1, 7)))
    if occupied == 6:
        return "6 reported / 6 max; full"
    return "%d reported / 6 max; up to %d free" % (occupied, 6 - occupied)

def receiver_details(receiver, devices):
    product = receiver.get("product_id", 0)
    vendor = receiver.get("vendor_id", 0)
    lines = [receiver.get("name") or "Receiver",
             "USB ID: %04X:%04X" % (vendor, product),
             "Receiver ID: %s" % (receiver.get("unique_id") or "Unavailable")]
    if vendor == 0x046d:
        lines.append("Pairing slots: " + slot_summary(product, devices))
    else:
        lines.append("Reported devices: %d" % len(devices))
    lines.append("Firmware version: Not yet available")
    return "\n".join(lines)

def device_details(device):
    model = device.get("model_info") or {}
    wpid = device.get("wpid")
    online = device.get("online") is True
    lines = [device_label(device), "Slot: %s" % device.get("slot", "?"),
             "Status: " + ("Online" if online else "Offline / unreachable"),
             "Device type: %s" % str(device.get("kind") or "Unknown").capitalize(),
             "Wireless product ID: " + ("%04X" % wpid if type(wpid) is int else "Unavailable"),
             "Battery: " + battery_label(device)]
    unit = model.get("unit_id")
    if isinstance(unit, list) and len(unit) == 4 and all(type(b) is int and 0 <= b <= 255 for b in unit):
        lines.append("Unit ID: " + "".join("%02X" % b for b in unit))
    if model.get("serial_number"):
        lines.append("Serial: " + str(model["serial_number"]))
    if not online:
        lines.append("Slot retained; wake the device to read its identity and enable removal.")
    return "\n".join(lines)
