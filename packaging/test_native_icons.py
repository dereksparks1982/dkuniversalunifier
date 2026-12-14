import tempfile
import unittest
from pathlib import Path
from PIL import Image
from native_icons import create_icons,windows_version_info

class IconTests(unittest.TestCase):
    def test_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=create_icons(tmp)
            for name,fmt in (("png","PNG"),("ico","ICO"),("icns","ICNS")):
                with Image.open(paths[name]) as im:
                    self.assertEqual(im.format,fmt)
                    self.assertGreaterEqual(im.width,128)
                    im.load()
            with Image.open(paths["ico"]) as im:
                self.assertIn((16,16),im.ico.sizes())
                self.assertIn((256,256),im.ico.sizes())
    def test_windows_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=windows_version_info(Path(tmp)/"version.txt","0.3.9")
            self.assertIn("filevers=(0, 3, 9, 0)",p.read_text())
            self.assertIn("DK Softworks",p.read_text())
            with self.assertRaises(ValueError): windows_version_info(p,"0.3.99999")
