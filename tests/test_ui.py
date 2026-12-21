"""GUI smoke checks when a Tk desktop is available; headless runs skip safely."""
from pathlib import Path
import tkinter as tk
import unittest

from PIL import Image
import brand
import maker


class BrandTests(unittest.TestCase):
    def test_png_and_windows_icon(self):
        with Image.open(brand.ASSETS/"localcut-icon.png") as im:
            self.assertEqual(im.size,(512,512))
            self.assertEqual(im.mode,"RGBA")
            self.assertEqual(im.getpixel((0,0))[3],0)
        with Image.open(brand.ASSETS/"localcut.ico") as im:
            self.assertTrue({(16,16),(32,32),(256,256)}.issubset(im.ico.sizes()))
        with Image.open(brand.ASSETS/"localcut-wordmark.png") as im:
            self.assertEqual(im.size,(1280,320))


class DesktopTests(unittest.TestCase):
    def test_dependency_dialog_can_close(self):
        try:
            root = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"Tk desktop unavailable: {e}")
        try:
            from launcher import dependency_dialog
            root.after(250, root.quit)
            self.assertIsNone(dependency_dialog(root, "synthetic missing dependency"))
        finally:
            root.destroy()

    def test_main_and_tool_window_layout(self):
        try:
            root=tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"Tk desktop unavailable: {e}")
        try:
            app=maker.App(root)
            for width,height in ((900,600),(1280,720)):
                root.geometry(f"{width}x{height}")
                root.update_idletasks()
                # The central pane may shrink, but the output action stays visible.
                self.assertTrue(app.export_button.winfo_ismapped())
                bottom=root.winfo_rooty()+root.winfo_height()
                self.assertLessEqual(app.export_button.winfo_rooty()+app.export_button.winfo_height(),bottom)
                self.assertEqual(len(app.toolbar_buttons),8)
            app.open_editor();root.update_idletasks()
            self.assertTrue(app.editor_window.winfo_exists())
            app.open_smart();root.update_idletasks()
            self.assertTrue(app.smart_window.winfo_exists())
            from ai_setup import open_setup
            setup=open_setup(root);root.update_idletasks()
            self.assertTrue(setup.winfo_exists())
            setup.destroy()
        finally:
            root.destroy()


if __name__=="__main__":
    unittest.main()
