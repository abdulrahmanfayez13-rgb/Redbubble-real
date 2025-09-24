import os
import requests
from image_utils import ensure_png_with_transparency
from error_logger import log_error

GENERATED_DIR = "generated"

BANNED_KEYWORDS = [
    "disney", "marvel", "star wars", "harry potter", "pokemon", "batman", "spiderman",
    "nike", "adidas", "apple", "google", "microsoft", "elon musk", "taylor swift",
    "mario", "sonic", "cartoon network", "simpsons", "spongebob",
    # Expand as needed
]

def is_prompt_safe(prompt):
    prompt_lower = prompt.lower()
    return not any(word in prompt_lower for word in BANNED_KEYWORDS)

def generate_image(prompt, out_path):
    if not is_prompt_safe(prompt):
        log_error("Prompt Filtering", f"Prompt blocked: {prompt}")
        print(f"Blocked unsafe prompt: {prompt}")
        return False
    try:
        # Pollinations API URL
        url = f"https://image.pollinations.ai/prompt/{prompt}"
        response = requests.get(url)

        if response.status_code != 200:
            raise Exception(f"Pollinations API failed: {response.status_code}")

        with open(out_path, 'wb') as f:
            f.write(response.content)

        # Post-process to ensure PNG with transparency (optional)
        final_path = ensure_png_with_transparency(out_path)
        if not final_path:
            log_error("Post Processing", f"Failed for {out_path}")
            return False

        print(f"Image saved and processed: {final_path}")
        return True
    except Exception as e:
        log_error("Image Generation", f"{prompt} failed: {e}")
        print(f"Error generating image for prompt: {prompt}, error: {e}")
        return False

if __name__ == "__main__":
    if not os.path.exists("../logs"):
        os.makedirs("../logs")
    if not os.path.exists(GENERATED_DIR):
        os.makedirs(GENERATED_DIR)
    with open("prompts/themes.txt", "r") as fin:
        for i, theme in enumerate(fin):
            theme = theme.strip()
            if not theme:
                continue
            prompt = f"High quality, transparent background PNG of {theme}, suitable for print on demand"
            out_file = f"{GENERATED_DIR}/{i+1}_{theme.replace(' ', '_')}.png"
            generate_image(prompt, out_file)
