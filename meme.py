"""
Best-effort script to collect public trending post text (captions/alt/og:description)
from Instagram and TikTok public pages, extract keywords likely popular with ages 10-30,
and append a generated prompt to prompts/themes.txt.

IMPORTANT:
- This is a best-effort scraper for public pages only. It may fail or return limited data
  because Instagram and TikTok use heavy JS and anti-bot measures.
- For reliable, production use use official APIs and respect platforms' Terms of Service.
- The script uses polite rate limiting and a browser-like User-Agent.
"""
import os
import time
import requests
import re
import collections
import random
import json

try:
    from bs4 import BeautifulSoup
except Exception:
    BeautifulSoup = None

USER_AGENT = "TrendPromptBot/1.0 (+https://github.com/yourname)"
THEMES_FILE = "prompts/themes.txt"
STOPWORDS = {
    "the","and","for","with","that","this","from","have","they","you","your",
    "about","what","when","where","who","why","how","its","not","but",
    "are","was","were","has","had","will","just","like","get","can","out",
    "all","one","new","his","her","she","he","them","our","us","i","me",
    "in","on","at","by","of","to","a","an","is","lol","omg"
}
TREND_HASHTAGS_YOUTH = {
    "fyp","foryou","foryoupage","meme","memes","viral","trend","trending","challenge",
    "asmr","aesthetic","vibe","vibes","vaporwave","grunge","softcore","cozy","alt",
    "teen","genz","millennial","college","student","studyblr","gaming","gamer","kpop"
}

HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}

def fetch_instagram_explore(limit=30, timeout=15):
    """
    Best-effort fetch of textual items from Instagram explore page.
    Returns list of caption-like strings.
    """
    url = "https://www.instagram.com/explore/"
    out = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        if r.status_code != 200:
            return out
        html = r.text
        # Try to extract JSON embedded in <script> window._sharedData or script type="application/ld+json"
        if BeautifulSoup:
            soup = BeautifulSoup(html, "html.parser")
            # ld+json blocks may contain descriptive data
            for s in soup.find_all("script", type="application/ld+json"):
                try:
                    d = json.loads(s.string or "{}")
                    desc = d.get("description") or d.get("headline") or ""
                    if desc:
                        out.append(desc.strip())
                except Exception:
                    continue
            # fallback: pull image alts
            imgs = soup.find_all("img")
            for img in imgs:
                if len(out) >= limit:
                    break
                alt = (img.get("alt") or "").strip()
                if alt and len(alt) > 3:
                    out.append(alt)
        else:
            # quick regex: extract alt="..."
            for m in re.finditer(r'alt=["\']([^"\']+)["\']', html, flags=re.I):
                if len(out) >= limit:
                    break
                alt = m.group(1).strip()
                if alt and len(alt) > 3:
                    out.append(alt)
        # dedupe & trim
        seen = set()
        out2 = []
        for t in out:
            t = re.sub(r"\s+", " ", t).strip()
            if t and t.lower() not in seen:
                seen.add(t.lower())
                out2.append(t)
        return out2[:limit]
    except Exception:
        return out

def fetch_tiktok_trending(limit=40, timeout=15):
    """
    Best-effort fetch of textual items from TikTok discover/trending pages.
    Returns list of caption/hashtag-like strings.
    """
    urls = [
        "https://www.tiktok.com/foryou",
        "https://www.tiktok.com/discover",
        "https://www.tiktok.com/tag/fyp",
    ]
    out = []
    for url in urls:
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout)
            if r.status_code != 200:
                continue
            html = r.text
            if BeautifulSoup:
                soup = BeautifulSoup(html, "html.parser")
                # OG description or meta tags often summarize trending topics
                og = soup.find("meta", property="og:description") or soup.find("meta", attrs={"name":"description"})
                if og and og.get("content"):
                    out.append(og["content"].strip())
                # find alt texts for images
                for img in soup.find_all("img"):
                    if len(out) >= limit:
                        break
                    alt = (img.get("alt") or "").strip()
                    if alt and len(alt) > 3:
                        out.append(alt)
                # find text nodes that look like hashtags/captions
                for tag in soup.find_all(text=True):
                    if len(out) >= limit:
                        break
                    txt = tag.strip()
                    if txt and (txt.startswith("#") or len(txt.split()) <= 6 and any(h in txt.lower() for h in TREND_HASHTAGS_YOUTH)):
                        out.append(txt)
            else:
                # regex fallbacks: meta description and hashtags
                m = re.search(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']+)["\']', html, flags=re.I)
                if m:
                    out.append(m.group(1).strip())
                for m in re.finditer(r'#[\w\d_]+', html):
                    if len(out) >= limit:
                        break
                    out.append(m.group(0))
            time.sleep(1)
        except Exception:
            continue
        if len(out) >= limit:
            break
    # dedupe & trim
    seen = set()
    filtered = []
    for t in out:
        t = re.sub(r"\s+", " ", t).strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            filtered.append(t)
    return filtered[:limit]

def extract_keywords(texts, top_n=5):
    counter = collections.Counter()
    for text in texts:
        text = re.sub(r"http\S+","", text)
        text = re.sub(r"[^\w\s'#-]", " ", text)  # preserve # and '
        for token in re.split(r"\s+", text.lower()):
            token = token.strip("'\"# ")
            if not token or token in STOPWORDS or len(token) < 3:
                continue
            counter[token] += 1
    return [w for w, _ in counter.most_common(top_n)]

def is_youth_oriented(texts):
    """
    Heuristic: check for hashtags/keywords popular with 10-30 y/o.
    """
    joined = " ".join(texts).lower()
    score = 0
    for tag in TREND_HASHTAGS_YOUTH:
        if tag in joined:
            score += 1
    # also check for short-form platform markers
    if "tiktok" in joined or "fyp" in joined or "meme" in joined or "viral" in joined:
        score += 2
    return score >= 1

def pick_style_from_texts(texts):
    t = " ".join(texts).lower()
    if "aesthetic" in t or "vaporwave" in t:
        return "aesthetic, pastel tones"
    if "pixel" in t or "8-bit" in t:
        return "pixel art"
    if "photoreal" in t or "photo" in t:
        return "photorealistic"
    if "meme" in t or "funny" in t:
        return "comic/meme style"
    return random.choice(["minimalist", "flat vector", "detailed illustration", "bold graphic"])

def generate_prompt_from_keywords(keywords, style):
    if not keywords:
        return None
    phrase = " ".join(keywords)
    prompt = f"High quality, transparent background PNG of {phrase}, {style}, suitable for print on demand"
    prompt = re.sub(r"\s+", " ", prompt).strip()
    return prompt

def append_prompt_to_file(prompt, themes_file=THEMES_FILE):
    os.makedirs(os.path.dirname(themes_file), exist_ok=True)
    existing = set()
    if os.path.exists(themes_file):
        with open(themes_file, "r", encoding="utf-8") as f:
            existing = {line.strip() for line in f if line.strip()}
    if prompt in existing:
        print("Prompt already exists — skipping.")
        return False
    with open(themes_file, "a", encoding="utf-8") as f:
        f.write(prompt + "\n")
    print(f"Appended prompt: {prompt}")
    return True

def main():
    # gather candidate texts
    ig = fetch_instagram_explore(limit=60)
    time.sleep(1)
    tt = fetch_tiktok_trending(limit=80)
    combined = ig + tt
    if not combined:
        print("No trending data found from sources.")
        return
    # filter to youth-oriented content
    youth_texts = [t for t in combined if any(h in t.lower() for h in TREND_HASHTAGS_YOUTH) or len(t.split()) <= 6]
    pool = youth_texts if youth_texts else combined
    # extract keywords and style
    keywords = extract_keywords(pool, top_n=4)
    style = pick_style_from_texts(pool)
    prompt = generate_prompt_from_keywords(keywords, style)
    if prompt:
        append_prompt_to_file(prompt)
    else:
        print("Unable to generate prompt.")

if __name__ == "__main__":
    main()