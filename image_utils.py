from PIL import Image, ImageFilter
import os

def _pre_upscale(src_path, factor=2):
    try:
        img = Image.open(src_path).convert("RGB")
        w, h = img.size
        up = img.resize((w * factor, h * factor), Image.LANCZOS)
        up_path = os.path.splitext(src_path)[0] + f"_up{factor}x.png"
        up.save(up_path, "PNG")
        return up_path, (w, h)
    except Exception as e:
        print(f"pre-upscale error: {e}")
        return src_path, None

def remove_background_rembg(image_path, out_path=None, upscale_factor=2):
    """
    1) Optional upscale (improves edge quality)
    2) rembg (alpha-matting)
    3) Alpha refine + halo cleanup
    4) Trim transparent borders
    5) Downscale back if upscaled
    """
    try:
        up_path, orig_size = _pre_upscale(image_path, factor=upscale_factor) if upscale_factor > 1 else (image_path, None)

        from rembg import remove, new_session
        with open(up_path, "rb") as f:
            data = f.read()
        session = new_session("u2net")
        result = remove(
            data,
            session=session,
            alpha_matting=True,
            alpha_matting_foreground_threshold=240,
            alpha_matting_background_threshold=10,
            alpha_matting_erode_size=10,
        )

        if out_path is None:
            # Always use the format: {theme}_cut.png
            base = os.path.splitext(os.path.basename(image_path))[0]
            out_path = os.path.join(os.path.dirname(image_path), f"{base}_cut.png")
        tmp_path = out_path.replace(".png", "_raw.png")
        with open(tmp_path, "wb") as f:
            f.write(result)

        refined = refine_alpha_and_halo(tmp_path)
        trimmed = trim_transparent(refined, pad=4)

        # Do NOT resize back to original size after trimming to avoid stretching
        Image.open(trimmed).save(out_path, "PNG")

        for p in set([tmp_path, refined, trimmed]) - {out_path}:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass

        return out_path
    except Exception as e:
        print(f"rembg error: {e}")
        return None

def refine_alpha_and_halo(png_path, erode_px=1, blur_radius=1.2, white_thr=245):
    try:
        img = Image.open(png_path).convert("RGBA")
        r, g, b, a = img.split()

        for _ in range(max(1, erode_px)):
            a = a.filter(ImageFilter.MinFilter(3))
        a = a.filter(ImageFilter.GaussianBlur(blur_radius))

        img = Image.merge("RGBA", (r, g, b, a))

        px = img.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                pr, pg, pb, pa = px[x, y]
                if pa < 220 and pr >= white_thr and pg >= white_thr and pb >= white_thr:
                    px[x, y] = (pr, pg, pb, 0)

        out = os.path.splitext(png_path)[0] + "_refine.png"
        img.save(out, "PNG")
        return out
    except Exception as e:
        print(f"refine error: {e}")
        return png_path

def trim_transparent(png_path, pad=2):
    try:
        img = Image.open(png_path).convert("RGBA")
        bbox = img.getchannel("A").getbbox()
        if not bbox:
            return png_path
        left = max(0, bbox[0] - pad)
        top = max(0, bbox[1] - pad)
        right = min(img.width, bbox[2] + pad)
        bottom = min(img.height, bbox[3] + pad)
        cropped = img.crop((left, top, right, bottom))
        out = os.path.splitext(png_path)[0] + "_trim.png"
        cropped.save(out, "PNG")
        return out
    except Exception as e:
        print(f"trim error: {e}")
        return png_path

def _has_transparency(png_path):
    try:
        im = Image.open(png_path)
        if im.mode in ("RGBA", "LA"):
            alpha = im.getchannel("A")
            return alpha.getextrema()[0] < 255
        return False
    except Exception:
        return False

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 image_utils.py /path/to/image [upscale_factor]")
        raise SystemExit(0)
    src = sys.argv[1]
    upscale = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    if not os.path.exists(src):
        print(f"File not found: {src}")
        raise SystemExit(1)
    print(f"[1/3] Removing background (upscale x{upscale})...")
    out = remove_background_rembg(src, upscale_factor=upscale)
    if not out:
        print("Background removal failed.")
        raise SystemExit(2)
    print(f"[2/3] Edge refine + trim done.")
    print(f"[3/3] Final: {out}")