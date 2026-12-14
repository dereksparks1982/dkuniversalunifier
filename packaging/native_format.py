"""Inspect native executable headers; smoke tests are a separate requirement."""
import struct

def check_native(path,target):
    family,arch=target.split("-",1)
    with path.open("rb") as f:
        h=f.read(64)
        if len(h)<64: raise ValueError("Truncated executable: "+str(path))
        if family=="windows":
            if h[:2]!=b"MZ": raise ValueError("Missing PE DOS header: "+str(path))
            offset=struct.unpack_from("<I",h,60)[0]
            if offset<64 or offset>16*1024*1024: raise ValueError("Invalid PE offset")
            f.seek(offset)
            pe=f.read(26)
            machine={"x86_64":0x8664,"arm64":0xaa64}[arch]
            if len(pe)!=26 or pe[:4]!=b"PE\0\0" or struct.unpack_from("<H",pe,4)[0]!=machine or struct.unpack_from("<H",pe,24)[0]!=0x20b:
                raise ValueError("Incorrect PE architecture or format: "+str(path))
        elif family=="linux":
            machine={"x86_64":62,"arm64":183}[arch]
            if h[:6]!=b"\x7fELF\x02\x01" or struct.unpack_from("<H",h,18)[0]!=machine or struct.unpack_from("<H",h,16)[0] not in (2,3):
                raise ValueError("Incorrect ELF architecture or format: "+str(path))
        elif family=="macos":
            cpu={"x86_64":0x01000007,"arm64":0x0100000c}[arch]
            if h[:4]!=b"\xcf\xfa\xed\xfe" or struct.unpack_from("<I",h,4)[0]!=cpu or struct.unpack_from("<I",h,12)[0]!=2:
                raise ValueError("Incorrect Mach-O architecture or format: "+str(path))
        else: raise ValueError("Unknown native target")
