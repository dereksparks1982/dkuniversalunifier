"""Read-only firmware assessment; never authorizes a firmware write."""
import re

def assess(receiver):
    vendor,pid=receiver.get("vendor_id"),receiver.get("product_id")
    raw=receiver.get("dk_status")
    status=raw if isinstance(raw,dict) else {}
    raw=status.get("firmware")
    firmware=raw if isinstance(raw,dict) else {}
    version=firmware.get("version")
    boot=firmware.get("bootloader")
    family="Unknown"
    chipset="Not established"
    signature="Unknown"
    if vendor==0x046d and pid in (0xc52b,0xc532):
        family="Logitech Unifying"
        # HID++ selector 4 reports a candidate bootloader version. It has
        # not been checked against USB descriptor/config data on hardware.
        if isinstance(boot,str) and re.fullmatch(r"[0-9A-Fa-f]{2}\.[0-9A-Fa-f]{2}",boot):
            major,minor=(int(p,16) for p in boot.split("."))
            if major in (1,3):
                chipset=("Nordic family" if major==1 else "Texas Instruments family")+" (inferred)"
                threshold=4 if major==1 else 2
                signature=("Signed payload expected" if minor>=threshold else "Older unsigned-payload family candidate")+" (inferred)"
    elif vendor==0x046d and pid==0xc548:
        family="Logi Bolt"
        signature="Signed payload expected (upstream family policy)"
    return {"family":family,"chipset":chipset,
            "firmware":version if isinstance(version,str) else "Unavailable",
            "bootloader":boot if isinstance(boot,str) else "Unavailable",
            "signature":signature,"programming":"Disabled; no validated programming path"}

def report(groups,stale):
    lines=["DK Firmware Centre — read-only inventory",
           "Snapshot may be outdated. Refresh Advanced." if stale else "Connection snapshot unchanged at last scan.",
           "Version reads and chipset/signature inferences require physical validation.",
           "No receiver is authorized for programming. No firmware data or pairing secrets exported.",""]
    for i,group in enumerate(groups,1):
        receiver=group.get("receiver") or {}
        fields=assess(receiver)
        vendor,pid=receiver.get("vendor_id"),receiver.get("product_id")
        usb="%04X:%04X"%(vendor,pid) if type(vendor) is int and type(pid) is int else "Unavailable"
        lines.extend(["Receiver %d — %s"%(i,fields["family"]),"USB ID: "+usb,
                      "Firmware: "+fields["firmware"],"Bootloader: "+fields["bootloader"],
                      "Chipset: "+fields["chipset"],"Signature policy: "+fields["signature"],
                      "Programming: "+fields["programming"],""])
    if not groups: lines.append("No receivers reported. Refresh Advanced with a receiver connected.")
    return "\n".join(lines)
