"""Build-only rasterization of DK's original assets/dkuniversalunifier.svg geometry."""
from pathlib import Path
from PIL import Image, ImageDraw

def create_icons(root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    scale=8
    im=Image.new("RGBA",(128*scale,128*scale),(0,0,0,0))
    d=ImageDraw.Draw(im)
    def rect(box,radius,color):
        d.rounded_rectangle(tuple(x*scale for x in box),radius=radius*scale,fill=color)
    rect((3,3,125,125),20,"#333333")
    rect((43,49,85,105),9,"#e67e22")
    rect((51,23,77,54),3,"#dedede")
    rect((56,30,62,40),0,"#555555")
    rect((66,30,72,40),0,"#555555")
    for a,b in [((23,78),(36,78)),((92,78),(105,78)),((20,61),(32,67)),
                ((96,67),(108,61)),((20,95),(32,89)),((96,89),(108,95))]:
        points=[tuple(v*scale for v in point) for point in (a,b)]
        d.line(points,fill="#f0f0f0",width=5*scale)
        for x,y in points:
            q=2.5*scale
            d.ellipse((x-q,y-q,x+q,y+q),fill="#f0f0f0")
    png=root/"dkuniversalunifier.png"
    ico=root/"dkuniversalunifier.ico"
    icns=root/"dkuniversalunifier.icns"
    im.resize((256,256),Image.Resampling.LANCZOS).save(png)
    im.resize((256,256),Image.Resampling.LANCZOS).save(ico,sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
    im.save(icns)
    return {"png":png,"ico":ico,"icns":icns}

def windows_version_info(path, version):
    parts=tuple(int(p) for p in version.split("."))+(0,)
    if len(parts)!=4 or any(not 0<=p<=65535 for p in parts):
        raise ValueError("Invalid Windows version")
    info=f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={parts!r}, prodvers={parts!r}, mask=0x3f,
    flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'DK Softworks'),
    StringStruct('FileDescription', 'DK Universal Unifier'),
    StringStruct('FileVersion', '{version}'),
    StringStruct('InternalName', 'DKUniversalUnifier'),
    StringStruct('OriginalFilename', 'DKUniversalUnifier.exe'),
    StringStruct('ProductName', 'DK Universal Unifier'),
    StringStruct('ProductVersion', '{version}')
  ])]), VarFileInfo([VarStruct('Translation', [1033,1200])])])"""
    Path(path).write_text(info,encoding="utf-8")
    return Path(path)
