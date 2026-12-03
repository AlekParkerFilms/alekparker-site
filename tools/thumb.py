"""Make a site thumbnail from a screenshot: keep its colors, crop to 16:9, save a 1920x1080 sRGB JPG.

Usage: python3 tools/thumb.py SOURCE.png OUTPUT_NAME [--trim-corner] [--trim-bottom]
  --trim-corner  remove Safari's Live Text icon in the bottom-right corner
  --trim-bottom  remove a timecode or bar along the bottom edge
"""
import io, sys
from PIL import Image, ImageCms

SRGB = ImageCms.createProfile("sRGB")


def to_srgb(im):
    """Convert from the image's embedded color profile (e.g. Display P3 on Mac screenshots) to sRGB."""
    icc = im.info.get("icc_profile")
    im = im.convert("RGB")
    if icc:
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        im = ImageCms.profileToProfile(im, src, SRGB, renderingIntent=ImageCms.Intent.PERCEPTUAL, outputMode="RGB")
    return im


def make(src, out, trim_corner=False, trim_bottom=False):
    im = to_srgb(Image.open(src))
    w, h = im.size
    if trim_corner:
        cw = w - int(w * 0.03); ch = int(cw * 9 / 16)
        box = (0, 0, cw, min(ch, h))
    elif trim_bottom:
        ch = h - int(h * 0.025); cw = int(ch * 16 / 9); x0 = (w - cw) // 2
        box = (x0, 0, x0 + cw, ch)
    else:
        ch = int(w * 9 / 16)
        if ch <= h:
            y0 = (h - ch) // 2; box = (0, y0, w, y0 + ch)
        else:
            cw = int(h * 16 / 9); x0 = (w - cw) // 2; box = (x0, 0, x0 + cw, h)
    im.crop(box).resize((1920, 1080), Image.LANCZOS).save(
        f"static/assets/stills/{out}", quality=88, icc_profile=ImageCms.ImageCmsProfile(SRGB).tobytes())


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2], "--trim-corner" in sys.argv, "--trim-bottom" in sys.argv)
