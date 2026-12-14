"""Pure receiver presentation helpers; no hardware writes."""

def device_label(device):
    return device.get("codename") or "Device in slot %s" % device.get("slot", "?")

def receiver_choices(receivers, inventory):
    result = []
    for r in receivers:
        if r.get("protocol") != "logitech_unifying" or not isinstance(r.get("uid"), str) or not r["uid"].strip():
            continue
        matches = [g for g in (inventory or []) if g.get("receiver", {}).get("unique_id") == r["uid"] and g.get("receiver", {}).get("product_id") == r["product_id"]]
        if len(matches) == 1:
            devices = matches[0].get("paired", [])
            names = ", ".join(device_label(d) for d in devices) or "No devices reported"
            count = len({d.get("slot") for d in devices if isinstance(d.get("slot"), int)})
            summary = "%d reported / 6 max" % count if r["product_id"] in (0xc52b, 0xc532) else "%d reported" % count
        else:
            names, summary = "Device list unavailable", "Slots unknown"
        result.append(dict(r, label="%s | %s | %s" % (names, r["uid"], summary)))
    return result

def pairing_message(error):
    e = error.lower()
    if "permission denied" in e or "os error 13" in e:
        return "This computer has not granted access to the receiver. On Linux, run sh packaging/linux/enable-receiver-access.sh from the project directory, then reconnect the receiver and retry. Do not run the wizard as root."
    if "timed out" in e or "pairing error 0x01" in e:
        return "The receiver did not confirm a new pairing. Switch the device off, disconnect its old receiver if moving it, and retry. Wait for the instruction to switch it on. Check Advanced before repeating a pairing."
    if "pairing error 0x02" in e:
        return "The receiver reported an unsupported device. Check the wireless protocol and device model."
    if "pairing error 0x03" in e or "no free pairing slot" in e:
        return "The receiver reports no available pairing capacity. Check Advanced. No existing device will be removed automatically."
    if "pairing error 0x06" in e:
        return "The receiver reported a connection sequence timeout. Keep the device close and retry."
    if "cancelled" in e:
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
