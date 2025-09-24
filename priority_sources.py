import os
import time
import collections
import random
import re
import json
from pytrends.request import TrendReq
import tweepy


USER_AGENT = "TrendPromptBot/1.0 (+https://github.com/yourname)"
HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
THEMES_FILE = "prompts/themes.txt"

STOPWORDS = {
    "the","and","for","with","that","this","from","have","they","you","your",
    "about","what","when","where","who","why","how","its","not","but",
    "are","was","were","has","had","will","just","like","get","can","out",
    "all","one","new","his","her","she","he","them","our","us","i","me",
    "in","on","at","by","of","to","a","an","is","lol","omg","pin","pins",
    "tiktok","instagram","follow","followers","views","likes","comments",
}

YOUTH_TAGS = {
    "fyp","foryou","foryoupage","meme","memes","viral","trend","trending","challenge",
    "asmr","aesthetic","vibe","vibes","vaporwave","kpop","gaming","gamer","tiktok",
}

# Subjects we like to generate designs for (expand as you wish)
SUBJECT_WHITELIST = {
    "beer","cat","cats","dog","dogs","frog","shark","mushroom","skull","pumpkin","ghost",
    "dragon","bear","owl","raccoon","fox","koala","panda","hamster","capybara","snake",
    "coffee","boba","bubble","tea","ramen","burger","pizza","taco","sushi","donut","cookie",
    "spaceship","astronaut","robot","skateboard","banana","avocado","pineapple","cactus",
    "flower","rose","sunflower","dinosaur","dino","unicorn","mermaid","corgi","catgirl",
}

DESCRIPTORS = [
    "with sunglasses",
    "holding coffee",
    "with flowers",
    "in astronaut suit",
    "as a kawaii chibi",
    "neon outline",
    "vaporwave style",
    "with retro vibes",
    "with sparkles",
    "reading a book",
    "skateboarding",
    "with bubble tea",
    "wearing headphones",
    "as a pixel art",
]

def _clean_text(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s).strip()
    return s

def fetch_priority_texts(limit: int = 60):
    results = []
    seen = set()
    # --- Google Trends ---
    try:
        pytrends = TrendReq()
        trending_searches = pytrends.trending_searches(pn='united_states')
        for trend in trending_searches[0][:limit]:
            t = str(trend).strip()
            tl = t.lower()
            if tl and tl not in seen:
                seen.add(tl)
                results.append(t)
            if len(results) >= limit:
                break
    except Exception as e:
        print(f"pytrends error: {e}")

    # --- Twitter Trends ---
    TWITTER_API_KEY = os.getenv("TWITTER_API_KEY")
    TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET")
    TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
    TWITTER_ACCESS_SECRET = os.getenv("TWITTER_ACCESS_SECRET")
    if all([TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET]):
        try:
            auth = tweepy.OAuth1UserHandler(
                TWITTER_API_KEY, TWITTER_API_SECRET,
                TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET
            )
            api = tweepy.API(auth)
            # WOEID 23424977 = United States
            trends = api.get_place_trends(id=23424977)
            for trend in trends[0]['trends']:
                name = trend['name']
                if name.startswith('#'):
                    t = name.strip('#').replace('_',' ')
                else:
                    t = name
                tl = t.lower()
                if tl and tl not in seen:
                    seen.add(tl)
                    results.append(t)
                if len(results) >= limit:
                    break
        except Exception as e:
            print(f"Twitter API error: {e}")
    else:
        print("Twitter API credentials not set. Skipping Twitter trends.")
    return results[:limit]

def extract_keywords(texts, top_n=8):
    counter = collections.Counter()
    for text in texts:
        text = re.sub(r"http\S+","", text)
        text = re.sub(r"[^\w\s'#-]", " ", text)  # safe char class
        for token in re.split(r"\s+", text.lower()):
            token = token.strip("'\"#- ")
            if not token or token in STOPWORDS or len(token) < 3:
                continue
            counter[token] += 1
    return [w for w, _ in counter.most_common(top_n)]

def collect_hashtags(texts):
    tags = []
    for t in texts:
        tags.extend([m.lower() for m in re.findall(r"#([a-z0-9_]+)", t, flags=re.I)])
    return tags

def pick_subject_and_descriptor(texts):
    tags = collect_hashtags(texts)
    keywords = extract_keywords(texts, top_n=20)

    # Prefer subjects from hashtags if in whitelist
    tag_counts = collections.Counter([t for t in tags if t in SUBJECT_WHITELIST])
    subject = None
    if tag_counts:
        subject = tag_counts.most_common(1)[0][0]

    # Fallback: pick from keywords that are in whitelist
    if not subject:
        for w in keywords:
            if w in SUBJECT_WHITELIST:
                subject = w
                break

    # Final fallback
    if not subject:
        subject = random.choice(["frog", "cat", "bear", "owl", "raccoon", "beer"])

    # Descriptor: random but lightly biased by text
    tjoined = " ".join(texts).lower()
    desc_pool = list(DESCRIPTORS)
    if "sunglass" in tjoined:
        desc_pool = ["with sunglasses"] + desc_pool
    if "coffee" in tjoined or "latte" in tjoined:
        desc_pool = ["holding coffee", "with bubble tea"] + desc_pool
    if "vaporwave" in tjoined or "aesthetic" in tjoined:
        desc_pool = ["vaporwave style", "with retro vibes"] + desc_pool
    descriptor = random.choice(desc_pool)

    # Normalize subject (simple singularization for a few plurals)
    singular_map = {"cats":"cat","dogs":"dog","mushrooms":"mushroom","dinosaurs":"dinosaur"}
    subject = singular_map.get(subject, subject)

    # Capitalize nicely
    theme = f"{subject.capitalize()} {descriptor}"
    return theme

def append_theme_to_file(theme, themes_file=THEMES_FILE):
    os.makedirs(os.path.dirname(themes_file), exist_ok=True)
    existing = set()
    if os.path.exists(themes_file):
        with open(themes_file, "r", encoding="utf-8") as f:
            existing = {line.strip() for line in f if line.strip()}
    if theme in existing:
        print("Theme already exists — skipping.")
        return False
    with open(themes_file, "a", encoding="utf-8") as f:
        f.write(theme + "\n")
    print(f"Appended theme to {themes_file}: {theme}")
    return True


def main(fetch_limit: int = 80):
    texts = fetch_priority_texts(limit=fetch_limit)
    if not texts:
        print("No priority texts found.")
        return
    # Prefer short/youth-oriented snippets
    youth_pool = [t for t in texts if any(tag in t.lower() for tag in YOUTH_TAGS) or len(t.split()) <= 6]
    pool = youth_pool if youth_pool else texts

    # Build a simple theme like "Beer with sunglasses"
    theme = pick_subject_and_descriptor(pool)
    append_theme_to_file(theme)

if __name__ == "__main__":
    main()