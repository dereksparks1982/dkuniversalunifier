"""Offline firmware workbench: images, source compilation and simulated programming."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import os

MAX_IMAGE=1024*1024
MAX_HEX_FILE=MAX_IMAGE*6
MAX_SOURCE=256*1024

def read_bounded(path,limit):
    with Path(path).open("rb") as f:
        data=f.read(limit+1)
    if len(data)>limit: raise ValueError("File exceeds workbench size limit")
    return data

def write_new(path,data):
    with Path(path).open("xb") as f:
        f.write(data)

def digest(data):
    return hashlib.sha256(data).hexdigest()

@dataclass(frozen=True)
class Image:
    base:int
    data:bytes
    def __post_init__(self):
        if type(self.base) is not int or not 0<=self.base<=0xffffffff:
            raise ValueError("Invalid image base")
        if not isinstance(self.data,bytes) or not 0<len(self.data)<=MAX_IMAGE or self.base+len(self.data)>0x100000000:
            raise ValueError("Invalid image size or address range")
    @property
    def sha256(self): return digest(self.data)
    def patch(self,address,replacement):
        if type(address) is not int or not isinstance(replacement,bytes) or not replacement:
            raise ValueError("Invalid patch")
        offset=address-self.base
        if offset<0 or offset+len(replacement)>len(self.data):
            raise ValueError("Patch outside image")
        return Image(self.base,self.data[:offset]+replacement+self.data[offset+len(replacement):])

def parse_ihex(raw):
    if len(raw)>MAX_HEX_FILE: raise ValueError("HEX exceeds limit")
    records={};upper=0;ended=False;lo=None;hi=None
    for line in raw.decode("ascii").splitlines():
        line=line.strip()
        if not line: continue
        if ended or not re.fullmatch(r":[0-9a-fA-F]{10,520}",line) or len(line)%2!=1:
            raise ValueError("Invalid HEX record")
        b=bytes.fromhex(line[1:])
        n=b[0];address=int.from_bytes(b[1:3],"big");kind=b[3];payload=b[4:-1]
        if n!=len(payload) or sum(b)%256: raise ValueError("HEX checksum or length mismatch")
        if kind==0:
            start=upper+address
            if address+n>65536 or start+n>0x100000000: raise ValueError("HEX address overflow")
            if n:
                lo=start if lo is None else min(lo,start)
                hi=start+n if hi is None else max(hi,start+n)
                if hi-lo>MAX_IMAGE: raise ValueError("HEX address span exceeds limit")
            for offset,value in enumerate(payload):
                if start+offset in records: raise ValueError("Overlapping HEX records")
                records[start+offset]=value
        elif kind==1:
            if n or address: raise ValueError("Invalid HEX EOF")
            ended=True
        elif kind in (2,4):
            if n!=2 or address: raise ValueError("Invalid extended address")
            upper=int.from_bytes(payload,"big")<<(4 if kind==2 else 16)
        elif kind in (3,5):
            # Preserve image bytes only; entry points cannot be round-tripped
            # by this editor and therefore must not be silently discarded.
            raise ValueError("HEX execution start records not supported in image editor")
        else: raise ValueError("Unknown HEX record type")
    if not ended or lo is None: raise ValueError("Empty or incomplete HEX image")
    if len(records)!=hi-lo:
        raise ValueError("Sparse HEX image: gaps require a target-specific memory map")
    return Image(lo,bytes(records[i] for i in range(lo,hi)))

def hex_record(kind,address,data):
    raw=bytes([len(data)])+address.to_bytes(2,"big")+bytes([kind])+data
    return ":"+(raw+bytes([-sum(raw)%256])).hex().upper()+"\n"

def encode_ihex(image):
    out=[];pos=0;upper=None
    while pos<len(image.data):
        address=image.base+pos
        bank=address>>16
        if bank!=upper:
            out.append(hex_record(4,0,bank.to_bytes(2,"big")));upper=bank
        n=min(16,len(image.data)-pos,65536-(address&65535))
        out.append(hex_record(0,address&65535,image.data[pos:pos+n]));pos+=n
    out.append(hex_record(1,0,b""))
    return "".join(out).encode("ascii")

def load_image(path,base=0):
    path=Path(path)
    raw=read_bounded(path,MAX_HEX_FILE if path.suffix.lower() in (".hex",".ihx") else MAX_IMAGE)
    return (parse_ihex(raw) if path.suffix.lower() in (".hex",".ihx") else Image(base,raw)),raw

def compile_8051(source,compiler):
    """Compile user-authored C using an explicitly selected SDCC executable.
    Output is an unvalidated build artifact, not approved receiver firmware.
    """
    if not isinstance(source,str) or not source.strip() or len(source.encode("utf-8"))>MAX_SOURCE:
        raise ValueError("Empty or oversized C source")
    compiler=Path(compiler).resolve(strict=True)
    if not compiler.is_file() or compiler.name.lower() not in ("sdcc","sdcc.exe"):
        raise ValueError("Select a trusted SDCC executable")
    with tempfile.TemporaryDirectory(prefix="dk-firmware-") as d:
        work=Path(d)
        (work/"main.c").write_text(source,encoding="utf-8")
        options={"creationflags":subprocess.CREATE_NO_WINDOW} if os.name=="nt" else {}
        result=subprocess.run([str(compiler),"-mmcs51","--out-fmt-ihx","main.c"],cwd=work,
                              capture_output=True,text=True,errors="replace",timeout=60,**options)
        log=(result.stdout+"\n"+result.stderr)[-24000:]
        if result.returncode: raise RuntimeError("SDCC failed:\n"+log)
        artifact=read_bounded(work/"main.ihx",MAX_HEX_FILE)
        return artifact,log

class SimulatedProgrammer:
    """In-memory target only. Never opens USB, HID, or a radio."""
    def __init__(self,original):
        self._original=original
        self._current=original
    def read(self): return self._current
    def backup(self): return self._original
    def program(self,image):
        if image.base!=self._original.base or len(image.data)!=len(self._original.data):
            raise ValueError("Image does not match simulated memory map")
        self._current=Image(image.base,bytes(image.data))
        if self.read()!=image: raise RuntimeError("Simulated verification failed")
        return self.read().sha256
    def restore(self):
        return self.program(self._original)
