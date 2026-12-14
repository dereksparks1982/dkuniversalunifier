"""Offline adapter for the upstream fwupd device JSON format.

No process execution, network, daemon, firmware parsing or hardware access.
Imported statements are untrusted diagnostic evidence, never write permission.
"""
import json
import re
from pathlib import Path

MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 4096
PROTOCOLS = {
    "com.logitech.unifying": "Logitech Unifying",
    "com.logitech.unifyingsigned": "Logitech Unifying",
    "com.logitech.bolt": "Logi Bolt",
}
INSTANCE = re.compile(r"(?:HIDRAW|USB)\\VEN_046D&DEV_(C52B|C532|C548)", re.I)
USB_INSTANCE = re.compile(r"USB\\VID_046D&PID_(C52B|C532|C548)", re.I)

def strings(value):
    return {v for v in value if isinstance(v,str)} if isinstance(value,list) else set()

def version(value):
    # Strict display grammar: never echo serials, device names or arbitrary fields.
    if isinstance(value,str) and len(value)<=40 and re.fullmatch(r"(?:RQR|BOT|RDF|BL)?[0-9A-Fa-f]{1,8}(?:[.B-][0-9A-Fa-f]{1,8}){0,5}",value):
        return value
    return "Unavailable"

def parse_export(payload):
    if not isinstance(payload,dict) or not isinstance(payload.get("Devices"),list):
        raise ValueError("Expected fwupd JSON object containing Devices")
    devices=payload["Devices"]
    if len(devices)>MAX_ROWS:
        raise ValueError("Too many device records")
    result=[]
    for item in devices:
        if not isinstance(item,dict) or item.get("Plugin")!="logitech_hidpp":
            continue
        protocols=strings(item.get("Protocols"))
        if isinstance(item.get("Protocol"),str):
            protocols.add(item["Protocol"])
        families={PROTOCOLS[p] for p in protocols if p in PROTOCOLS}
        pids=set()
        for ident in strings(item.get("InstanceIds")):
            m=INSTANCE.fullmatch(ident) or USB_INSTANCE.fullmatch(ident)
            if m: pids.add(m.group(1).upper())
        if len(pids)==1:
            families.add("Logi Bolt" if "C548" in pids else "Logitech Unifying")
        if len(families)!=1 or len(pids)>1:
            continue
        flags=strings(item.get("Flags"))
        signed="signed-payload" in flags
        unsigned="unsigned-payload" in flags
        signature="Conflicting or unavailable"
        if signed!=unsigned:
            signature="Signed payload reported" if signed else "Unsigned payload reported"
        result.append({"family":next(iter(families)),"pid":next(iter(pids)) if pids else "Unavailable",
                       "firmware":version(item.get("Version")),
                       "bootloader":version(item.get("VersionBootloader")),
                       "signature":signature})
    return result

def read_export(path):
    with Path(path).open("rb") as stream:
        data=stream.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:
        raise ValueError("Diagnostic file exceeds 4 MiB")
    return parse_export(json.loads(data.decode("utf-8-sig")))

def render(rows):
    lines=["Imported fwupd diagnostics (unverified, not a live scan)",
           "No records are matched to a connected receiver. Programming remains disabled.",""]
    for index,row in enumerate(rows,1):
        lines.extend(["Record %d: %s"%(index,row["family"]),
                      "USB product: "+row["pid"],"Firmware: "+row["firmware"],
                      "Bootloader: "+row["bootloader"],"Signature policy: "+row["signature"],""])
    if not rows: lines.append("No unambiguous Logitech receiver records found.")
    return "\n".join(lines)
