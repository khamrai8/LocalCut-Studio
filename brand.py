"""LocalCut Studio's original geometric mark and shared window branding."""
from pathlib import Path
import os
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parent / "assets"
BG = "#101518"
PANEL = "#181F23"
FIELD = "#111719"
BORDER = "#2D3A3F"
TEXT = "#E6EFEE"
MUTED = "#9EAFAE"
MINT = "#65E1C6"
ACCENT = "#204943"


def make_icon(size=512):
    """An L-shaped editing rail and a forward play mark with a diagonal cut."""
    tile = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle((32, 32, 992, 992), radius=220, fill="#131E22", outline="#30463F", width=18)
    # The rail / L. The beveled end suggests a cut point on a timeline.
    d.polygon([(225, 222), (380, 222), (380, 644), (742, 644),
               (608, 800), (225, 800)], fill=MINT)
    # Playhead / forward motion. Keep a deliberate gap from the L.
    d.polygon([(476, 222), (820, 426), (476, 630)], fill="#C8F9E9")
    return tile.resize((size, size), Image.Resampling.LANCZOS)


def set_app_identity():
    """Give Windows a stable taskbar app identity when supported."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LocalCutStudio.Desktop")
        except (OSError, AttributeError):
            pass


def window_icon(window):
    """Apply the original icon without requiring access to any external font."""
    from PIL import ImageTk
    owner = window._root()
    if not hasattr(owner, "_localcut_icon"):
        path = ASSETS / "localcut-icon.png"
        if path.is_file():
            with Image.open(path) as im:
                icon = im.convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
        else:
            icon = make_icon(64)
        owner._localcut_icon = ImageTk.PhotoImage(icon, master=owner)
    try:
        window.iconphoto(True, owner._localcut_icon)
        ico = ASSETS / "localcut.ico"
        if os.name == "nt" and ico.is_file():
            window.iconbitmap(str(ico))
    except Exception:
        # Native Tk's icon support varies by window manager.
        pass


def header_badge(parent, size=36):
    """Return a cached Tk-compatible brand image for a specific parent window."""
    from PIL import ImageTk
    return ImageTk.PhotoImage(make_icon(size), master=parent)


def make_wordmark():
    """Create a horizontal brand asset, without bundling fonts."""
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    def font(size, bold=False):
        candidates = [
            windows / ("segoeuib.ttf" if bold else "segoeui.ttf"),
            Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
        ]
        for path in candidates:
            if path.is_file():
                return ImageFont.truetype(str(path), size)
        return ImageFont.load_default(size=size)
    banner=Image.new("RGBA",(1280,320),(0,0,0,0))
    d=ImageDraw.Draw(banner)
    d.rounded_rectangle((3,3,1276,316),radius=38,fill=BG,outline=BORDER,width=3)
    mark=make_icon(228);banner.alpha_composite(mark,(48,46))
    bold=font(80,True);regular=font(29)
    x,y=320,81
    d.text((x,y),"LocalCut",fill=TEXT,font=bold,anchor="lt")
    offset=d.textlength("LocalCut ",font=bold)
    d.text((x+offset,y),"Studio",fill=MINT,font=bold,anchor="lt")
    d.text((x,184),"Your videos. Your AI. Your machine.",fill=MUTED,font=regular,anchor="lt")
    return banner


def save_assets():
    ASSETS.mkdir(exist_ok=True)
    im = make_icon()
    im.save(ASSETS / "localcut-icon.png")
    make_wordmark().save(ASSETS / "localcut-wordmark.png")
    im.save(ASSETS / "localcut.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


if __name__ == "__main__":
    save_assets()
