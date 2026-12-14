"""Pure receiver presentation helpers; no hardware writes."""

def device_label(device):
    return device.get("codename") or "Device in slot %s" % device.get("slot", "?")

def receiver_choices(receivers, inventory, status=None, allow_bolt=False):
    result = []
    identities = {}
    for r in receivers:
        uid = r.get("uid")
        if isinstance(uid, str) and uid.strip():
            key = uid.strip().casefold()
            identities[key] = identities.get(key, 0) + 1
    for r in receivers:
        bolt = r.get("protocol") == "logitech_bolt" and r.get("product_id") == 0xc548
        if (r.get("protocol") != "logitech_unifying" and not (allow_bolt and bolt)) or not isinstance(r.get("uid"), str) or not r["uid"].strip():
            continue
        if identities[r["uid"].strip().casefold()] != 1:
            continue
        matches = [g for g in (inventory or []) if g.get("receiver", {}).get("unique_id") == r["uid"] and g.get("receiver", {}).get("product_id") == r["product_id"]]
        full = False
        if len(matches) == 1:
            devices = matches[0].get("paired", [])
            full = r["product_id"] in (0xc52b, 0xc532, 0xc548) and set(range(1, 7)).issubset({d["slot"] for d in devices if type(d.get("slot")) is int})
            names = ", ".join(device_label(d) for d in devices) or "No devices reported"
            summary = slot_summary(r["product_id"], devices)
        else:
            names, summary = "Device list unavailable", "Slots unknown"
        measured = match_status(status, r["uid"], r["product_id"])
        if measured is not None:
            if measured.get("paired_count") is not None:
                summary = measured_summary(measured)
                full = measured.get("free_slots") == 0 or measured.get("paired_count") == 6
            if measured.get("stored_slots_complete"):
                names = ", ".join(device_label(d) for d in measured.get("stored_slots", [])) or names
        prefix = "Bolt (experimental) | " if bolt else ""
        result.append(dict(r, full=full, label=prefix + "%s | %s | %s" % (names, r["uid"], summary)))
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
    if product not in (0xc52b, 0xc532, 0xc548):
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
    measured = receiver.get("dk_status")
    if measured:
        lines.append(measured_summary(measured))
        fw = measured.get("firmware") or {}
        if fw.get("version"):
            lines.append("Firmware version: " + fw["version"] + (".B" + fw["build"] if fw.get("build") else ""))
            if fw.get("bootloader"): lines.append("Bootloader: " + fw["bootloader"])
        else: lines.append("Firmware version: Unavailable")
    else:
        lines.append("Firmware version: Not yet available")
    return "\n".join(lines)

def device_details(device):
    model = device.get("model_info") or {}
    wpid = device.get("wpid")
    online = device.get("online") is True
    lines = [device_label(device), "Slot: %s" % device.get("slot", "?"),
             "Status: " + ("Unknown (stored record)" if device.get("stored_only") else "Online" if online else "Offline / unreachable"),
             "Device type: %s" % str(device.get("kind") or "Unknown").capitalize(),
             "Wireless product ID: " + ("%04X" % wpid if type(wpid) is int else "Unavailable"),
             "Battery: " + battery_label(device)]
    unit = model.get("unit_id")
    if isinstance(unit, list) and len(unit) == 4 and all(type(b) is int and 0 <= b <= 255 for b in unit):
        lines.append("Unit ID: " + "".join("%02X" % b for b in unit))
    if model.get("serial_number"):
        lines.append("Serial: " + str(model["serial_number"]))
    if device.get("stored_serial"):
        lines.append("Stored pairing serial: " + str(device["stored_serial"]))
    if type(device.get("encrypted")) is bool:
        lines.append("Receiver-reported link encryption: " + ("Yes" if device["encrypted"] else "No"))
    if device.get("stored_only"):
        lines.append("Stored receiver record; live connection status not established.")
    elif not online:
        lines.append("Slot retained; a complete stored identity permits removal without waking the device.")
    return "\n".join(lines)

def match_status(status, uid, pid):
    if not uid: return None
    if not isinstance(uid,str): return None
    rows = [s for s in (status or []) if isinstance(s.get("uid"),str) and s["uid"].casefold()==uid.casefold() and not s.get("error")]
    return rows[0] if len(rows)==1 and rows[0].get("uid")==uid and rows[0].get("product_id")==pid else None

def measured_summary(status):
    count, capacity, free = (status.get(k) for k in ("paired_count","capacity","free_slots"))
    if type(count) is int and type(capacity) is int and type(free) is int and 0 <= count <= capacity and free == capacity-count:
        return "Receiver reports %d / %d paired; %d free" % (count,capacity,free)
    if type(count) is int:
        return "Receiver reports %d paired; capacity not confirmed" % count
    return "Receiver count unavailable or changed during scan"

def merge_inventory(inventory, status):
    # Only complete stable register snapshots may supplement missing slots.
    # Stored records can be used for removal only through exact identity validation.
    result = []
    seen = set()
    for group in inventory:
        r = dict(group.get("receiver") or {})
        paired = [dict(d) for d in group.get("paired", [])]
        s = match_status(status,r.get("unique_id"),r.get("product_id")) if r.get("vendor_id") == 1133 else None
        if s:
            seen.add((s["uid"],s["product_id"]))
            r["dk_status"] = s
            if s.get("stored_slots_complete"):
                existing = {d.get("slot"):d for d in paired}
                for stored in s.get("stored_slots",[]):
                    live = existing.get(stored["slot"])
                    if live is None:
                        paired.append(dict(stored,stored_only=True,online=False))
                    elif live.get("wpid") == stored.get("wpid") and stored.get("stored_serial"):
                        live["stored_serial"] = stored["stored_serial"]
        result.append(dict(group,receiver=r,paired=sorted(paired,key=lambda d:d.get("slot",0))))
    live_ids={g["receiver"]["unique_id"].casefold() for g in result
              if isinstance(g["receiver"].get("unique_id"),str)}
    for s in status or []:
        uid,pid = s.get("uid"),s.get("product_id")
        if isinstance(uid,str) and uid and uid.casefold() not in live_ids and (uid,pid) not in seen and match_status(status,uid,pid) is s:
            r = {"name":"Logi Bolt Receiver" if pid == 0xc548 else "Unifying Receiver","vendor_id":1133,"product_id":pid,"unique_id":uid,"dk_status":s}
            paired = [dict(d,stored_only=True,online=False) for d in s.get("stored_slots",[])] if s.get("stored_slots_complete") else []
            result.append({"receiver":r,"paired":paired})
    return result

def removal_arguments(receiver, device, inventory):
    """Return confirmed-operation arguments for a uniquely identified Unifying slot.

    Prefer a complete stored identity, including for sleeping devices. The
    engine independently rechecks the receiver and every stored identity.
    """
    import re
    uid,pid=receiver.get("unique_id"),receiver.get("product_id")
    slot,wpid=device.get("slot"),device.get("wpid")
    if receiver.get("vendor_id")!=0x046d or pid not in (0xc52b,0xc532):
        return None
    if not isinstance(uid,str) or not uid.strip() or type(slot) is not int or not 1<=slot<=6:
        return None
    if type(wpid) is not int or not 0<wpid<65535:
        return None
    same=[g for g in inventory if isinstance(g.get("receiver",{}).get("unique_id"),str)
          and g["receiver"]["unique_id"].casefold()==uid.casefold()]
    if len(same)!=1 or same[0].get("receiver")!=receiver:
        return None
    if sum(d.get("slot")==slot for d in same[0].get("paired",[]))!=1:
        return None
    status=receiver.get("dk_status") or {}
    serial=device.get("stored_serial")
    if status.get("stored_slots_complete"):
        rows=status.get("stored_slots") or []
        selected=[d for d in rows if d.get("slot")==slot]
        if len(selected)!=1 or selected[0].get("wpid")!=wpid:
            return None
        expected=selected[0].get("stored_serial")
        if serial is not None and serial!=expected:
            return None
        if isinstance(expected,str) and re.fullmatch("[0-9A-Fa-f]{8}",expected) and expected.upper() not in ("00000000","FFFFFFFF"):
            return ["unpair-stored",str(pid),uid,str(slot),str(wpid),expected,"--experimental","--confirm"]
    name=device.get("codename")
    if device.get("online") is True and not device.get("stored_only") and isinstance(name,str) and name.strip():
        return ["unpair",str(pid),uid,str(slot),str(wpid),name,"--confirm"]
    return None
