"""Explicit USB DFU discovery and readback through a selected local dfu-util.

No download, detach, reset, DfuSe addressing, privilege elevation or write.
Only devices already in DFU mode with a unique nonempty serial are eligible.
"""
from dataclasses import dataclass,asdict
from pathlib import Path
import base64
import json
import os
import re
import subprocess
import tempfile
from firmware_workbench import MAX_IMAGE,Image,digest,read_bounded,write_new

LINE=re.compile(r'^Found DFU: \[([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\] ver=([0-9a-fA-F]{4}), devnum=(\d+), cfg=(\d+), intf=(\d+), path="([^"]+)", alt=(\d+), name="([^"]*)", serial="([^"]*)" *$')
@dataclass(frozen=True)
class Target:
    vid:str
    pid:str
    revision:str
    devnum:int
    configuration:int
    interface:int
    path:str
    alt:int
    name:str
    serial:str
    def eligible(self):
        return (all(re.fullmatch(r"[0-9a-fA-F]{4}",x) for x in (self.vid,self.pid,self.revision))
                and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",self.serial) is not None
                and self.serial.lower() not in ("unknown","none","null","0","00000000")
                and re.fullmatch(r"[0-9]+-[0-9]+(?:\.[0-9]+)*",self.path) is not None
                and all(0<=n<=255 for n in (self.configuration,self.interface,self.alt))
                and 1<=self.devnum<=255)
    def selector(self):
        if not self.eligible():raise ValueError("DFU target identity is incomplete")
        return ["--device",","+self.vid+":"+self.pid,"--path",self.path,
                "--cfg",str(self.configuration),"--intf",str(self.interface),
                "--alt",str(self.alt),"--serial",","+self.serial]

def parse_list(text):
    result=[]
    for line in text.splitlines():
        if not line.startswith("Found DFU:"):continue
        m=LINE.fullmatch(line.strip())
        if m is None:raise ValueError("Unsupported DFU listing; no target selected")
        v,p,rev,dev,cfg,intf,path,alt,name,serial=m.groups()
        t=Target(v.lower(),p.lower(),rev.lower(),int(dev),int(cfg),int(intf),path,int(alt),name,serial)
        if t.eligible():result.append(t)
    return result

class DfuReadback:
    def __init__(self,tool):
        self.tool=Path(tool).resolve(strict=True)
        if self.tool.name.lower() not in ("dfu-util","dfu-util.exe") or not self.tool.is_file():
            raise ValueError("Select a trusted local dfu-util executable")
    def _run(self,args):
        options={"creationflags":subprocess.CREATE_NO_WINDOW} if os.name=="nt" else {}
        result=subprocess.run([str(self.tool),*args],capture_output=True,text=True,
                              errors="replace",timeout=90,**options)
        if result.returncode:raise RuntimeError("DFU operation failed:\n"+(result.stdout+"\n"+result.stderr)[-4000:])
        return result.stdout+"\n"+result.stderr
    def discover(self):
        return parse_list(self._run(["--list"]))
    def _verify(self,target):
        if not target.eligible():raise ValueError("Incomplete target identity")
        candidates=[t for t in self.discover() if t.vid==target.vid and t.pid==target.pid
                    and t.serial==target.serial and t.configuration==target.configuration
                    and t.interface==target.interface and t.alt==target.alt]
        if candidates!=[target]:raise RuntimeError("DFU target changed or is ambiguous; rescan")
    def read(self,target,expected_size):
        """Read twice; only identical complete reads count as a backup candidate.

        Expected size must be obtained from the exact device's documentation.
        Standard DFU only. No DfuSe address, runtime detach, or forced access.
        """
        if type(expected_size) is not int or not 1<=expected_size<MAX_IMAGE:
            raise ValueError("Enter documented upload length (1 to 1048575 bytes)")
        with tempfile.TemporaryDirectory(prefix="dk-dfu-") as d:
            first=None
            for index in range(2):
                self._verify(target)
                path=Path(d)/f"read-{index}.bin"
                self._run([*target.selector(),"--upload-size",str(expected_size+1),"--upload",str(path)])
                data=read_bounded(path,MAX_IMAGE)
                if len(data)!=expected_size:raise RuntimeError("Readback length differs from documented length")
                if first is None:first=data
                elif first!=data:raise RuntimeError("Readback changed between reads")
            self._verify(target)
            return first

def backup_bytes(target,data):
    if not target.eligible() or not isinstance(data,bytes) or not 0<len(data)<MAX_IMAGE:
        raise ValueError("Invalid backup")
    return (json.dumps({"schema":1,"kind":"standard-dfu-upload","target":asdict(target),
                        "length":len(data),"sha256":digest(data),
                        "data":base64.b64encode(data).decode("ascii")},indent=2)+"\n").encode("utf-8")

def load_backup(path):
    obj=json.loads(read_bounded(path,2*MAX_IMAGE))
    if obj.get("schema")!=1 or obj.get("kind")!="standard-dfu-upload":
        raise ValueError("Unsupported backup format")
    target=Target(**obj["target"])
    data=base64.b64decode(obj["data"],validate=True)
    if not target.eligible() or not 0<len(data)<MAX_IMAGE or len(data)!=obj["length"] or digest(data)!=obj["sha256"]:
        raise ValueError("Backup integrity failure")
    return target,data

def save_backup(path,target,data):
    write_new(path,backup_bytes(target,data))

def compare_images(original,edited):
    if original.base!=edited.base or len(original.data)!=len(edited.data):
        raise ValueError("Images have different memory ranges")
    total=0;ranges=[];start=None
    for i,(a,b) in enumerate(zip(original.data,edited.data)):
        if a!=b:
            total+=1
            if start is None:start=i
        elif start is not None:
            if len(ranges)<256:ranges.append((original.base+start,original.base+i-1))
            start=None
    if start is not None and len(ranges)<256:
        ranges.append((original.base+start,original.base+len(original.data)-1))
    return total,ranges
