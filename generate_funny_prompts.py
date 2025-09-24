import os
import random

THEMES_FILE = "prompts/themes.txt"

# Example subjects and descriptors for funny/niche prompts
SUBJECTS = [
    "apple", "banana", "avocado", "cat", "dog", "frog", "owl", "raccoon", "robot", "pumpkin", "mushroom", "skull", "cactus", "coffee", "donut", "cookie", "spaceship", "capybara", "panda", "snake", "unicorn", "mermaid"
]
DESCRIPTORS = [
    "with sunglasses", "holding coffee", "as a pixel art", "in astronaut suit", "as a kawaii chibi", "vaporwave style", "with retro vibes", "skateboarding", "with bubble tea", "wearing headphones", "with sparkles", "reading a book", "dancing", "playing video games", "wearing a funny hat", "with a mustache", "doing yoga", "in a disco outfit", "as a meme"
]

def generate_funny_prompt(subject=None, descriptor=None):
    if not subject:
        subject = random.choice(SUBJECTS)
    if not descriptor:
        descriptor = random.choice(DESCRIPTORS)
    return f"{subject.capitalize()} {descriptor}"

def main():
    # Read existing prompts
    prompts = set()
    if os.path.exists(THEMES_FILE):
        with open(THEMES_FILE, "r", encoding="utf-8") as f:
            prompts = {line.strip() for line in f if line.strip()}
    # Generate one unique funny/niche prompt
    tries = 0
    max_tries = 100
    prompt = None
    while tries < max_tries:
        candidate = generate_funny_prompt()
        if candidate not in prompts:
            prompt = candidate
            break
        tries += 1
    if not prompt:
        print("Could not generate a unique prompt after 100 tries.")
        return
    # Append to themes.txt
    os.makedirs(os.path.dirname(THEMES_FILE), exist_ok=True)
    with open(THEMES_FILE, "a", encoding="utf-8") as f:
        f.write(prompt + "\n")
    print(f"Generated and appended unique funny/niche prompt: {prompt}")

if __name__ == "__main__":
    main()
