import os
import requests

try:
    from error_logger import log_error
except Exception:
    def log_error(context, message):
        print(f"[{context}] {message}")

from image_utils import remove_background_rembg

GENERATED_DIR = "generated"

BANNED_KEYWORDS = [
    "disney","marvel","star wars","harry potter","pokemon","batman","spiderman",
    "nike","adidas","apple","google","microsoft","elon musk","taylor swift",
    "mario","sonic","cartoon network","simpsons","spongebob",
]

def is_prompt_safe(prompt: str) -> bool:
    pl = prompt.lower()
    return not any(b in pl for b in BANNED_KEYWORDS)

def generate_image_pollinations(prompt: str, out_path: str) -> bool:
    try:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(prompt)}"
        r = requests.get(url, timeout=40, headers={"User-Agent":"Mozilla/5.0"})
        if r.status_code == 200:
            with open(out_path, "wb") as f:
                f.write(r.content)
            print(f"Generated: {out_path}")
            return True
        log_error("Image Generation", f"{prompt} status {r.status_code}")
        return False
    except Exception as e:
        log_error("Image Generation", f"{prompt} error {e}")
        return False

if __name__ == "__main__":
    os.makedirs(GENERATED_DIR, exist_ok=True)
    themes_file = "prompts/themes.txt"
    if not os.path.exists(themes_file):
        print("No prompts/themes.txt found.")
        raise SystemExit(0)

    # Only process the newest prompt (last line)
    with open(themes_file, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    if not lines:
        print("No prompts found in themes.txt.")
        raise SystemExit(0)
    theme = lines[-1]
    if not is_prompt_safe(theme):
        print(f"Blocked: {theme}")
        raise SystemExit(0)
    raw_path = os.path.join(GENERATED_DIR, f"{theme.replace(' ', '_')}.png")
    final_path = os.path.join(GENERATED_DIR, f"{theme.replace(' ', '_')}_cut.png")
    if generate_image_pollinations(theme, raw_path):
        final = remove_background_rembg(raw_path, out_path=final_path, upscale_factor=2)
        print(f"Final: {final}")