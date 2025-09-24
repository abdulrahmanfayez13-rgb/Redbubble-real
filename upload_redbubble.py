import time
import os
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import os
import time
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException, WebDriverException
from config import REDBUBBLE_EMAIL, REDBUBBLE_PASSWORD, GENERATED_DIR
from error_logger import log_error


def wait_any(driver, selectors, timeout=20):
    for by, selector in selectors:
        try:
            return WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((by, selector))
            )
        except Exception:
            continue
    return None


def find_element_deep(driver, selectors, overall_timeout=20, per_try_timeout=3):
    end = time.time() + overall_timeout
    while time.time() < end:
        el = wait_any(driver, selectors, timeout=per_try_timeout)
        if el:
            return el
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        for frame in frames:
            try:
                driver.switch_to.frame(frame)
                el = wait_any(driver, selectors, timeout=per_try_timeout)
                if el:
                    driver.switch_to.default_content()
                    return el
            except Exception:
                pass
            finally:
                try:
                    driver.switch_to.default_content()
                except Exception:
                    pass
        time.sleep(0.25)
    return None


def wait_for_manual_captcha():
    try:
        input("CAPTCHA detected. Solve it in the browser, then press Enter here...")
    except Exception:
        time.sleep(20)

def is_cloudflare_challenge(html: str) -> bool:
    if not html:
        return False
    l = html.lower()
    return (
        "verifying you are human" in l
        or "just a moment" in l
        or "cf-turnstile" in l
        or "challenge-platform" in l
        or "needs to review the security of your connection" in l
    )


def upload_design(image_path, title, tags, description):
    opts = Options()
    opts.add_argument("--disable-blink-features=AutomationControlled")
    # Reduce obvious automation fingerprints
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-infobars")
    opts.add_argument("--window-size=1200,900")
    opts.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36")
    driver = webdriver.Chrome(options=opts)
    success = False
    try:
        try:
            driver.maximize_window()
        except Exception:
            pass
        print(f"Uploading image: {os.path.abspath(image_path)}")
        driver.get("https://www.redbubble.com/auth/login")
        # Best-effort DOM snapshot for debugging
        try:
            os.makedirs("logs", exist_ok=True)
            with open(os.path.join("logs", "login_page.html"), "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            driver.save_screenshot(os.path.join("logs", "login_page.png"))
            # Dump iframes too
            frames = driver.find_elements(By.TAG_NAME, "iframe")
            for idx, frame in enumerate(frames):
                try:
                    driver.switch_to.frame(frame)
                    with open(os.path.join("logs", f"login_iframe_{idx}.html"), "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                except Exception:
                    pass
                finally:
                    try:
                        driver.switch_to.default_content()
                    except Exception:
                        pass
        except Exception:
            pass

        consent = find_element_deep(driver, [
            (By.ID, "onetrust-accept-btn-handler"),
            (By.CSS_SELECTOR, "#onetrust-accept-btn-handler, .ot-sdk-container button[aria-label='Accept all']"),
            (By.XPATH, "//button[contains(., 'Accept') or contains(., 'Agree') or contains(., 'Got it')]")
        ], overall_timeout=5)
        if consent:
            try:
                consent.click(); time.sleep(0.5)
            except Exception:
                pass

        email_btn = find_element_deep(driver, [
            (By.CSS_SELECTOR, "button[data-testid='email-button']"),
            (By.CSS_SELECTOR, "a[data-testid='email-button']"),
            (By.XPATH, "//button[contains(., 'Continue with email') or contains(., 'Log in with email')]")
        ], overall_timeout=5)
        if email_btn:
            try:
                email_btn.click(); time.sleep(0.8)
            except Exception:
                pass

        email_input = find_element_deep(driver, [
            (By.NAME, "usernameOrEmail"),
            (By.CSS_SELECTOR, "input[name='usernameOrEmail']"),
            (By.ID, "ReduxFormInput1"),
            (By.NAME, "username"), (By.NAME, "email"), (By.ID, "email"),
            (By.CSS_SELECTOR, ".login-form input[type='text']")
        ], overall_timeout=20)
        if not email_input:
            print("Could not find email/username field on login page.")
            # Write additional snapshot right now
            try:
                with open(os.path.join("logs", "login_page_after_fail.html"), "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                driver.save_screenshot(os.path.join("logs", "login_page_after_fail.png"))
            except Exception:
                pass
            return False
        try:
            email_input.clear(); email_input.send_keys(REDBUBBLE_EMAIL)
        except Exception:
            pass

        next_btn = find_element_deep(driver, [
            (By.CSS_SELECTOR, "button[data-testid='login-continue']"),
            (By.XPATH, "//button[contains(., 'Next') or contains(., 'Continue')]")
        ], overall_timeout=5)
        if next_btn:
            try:
                next_btn.click(); time.sleep(1.0)
            except Exception:
                pass

        pwd_input = find_element_deep(driver, [
            (By.NAME, "password"), (By.ID, "password"), (By.CSS_SELECTOR, "input[type='password']")
        ], overall_timeout=20)
        if not pwd_input:
            print("Could not find password field on login page.")
            return False
        try:
            pwd_input.clear(); pwd_input.send_keys(REDBUBBLE_PASSWORD)
        except Exception:
            pass

        submit = find_element_deep(driver, [
            (By.XPATH, "//button[contains(., 'Log In') or contains(., 'Login')]") ,
            (By.CSS_SELECTOR, ".login-form button[type='submit']"),
            (By.CSS_SELECTOR, "button[data-testid='login-submit']"),
            (By.CSS_SELECTOR, "button[type='submit']"),
            (By.XPATH, "//button[contains(., 'Sign in') or contains(., 'Sign In')]")
        ], overall_timeout=20)
        if not submit:
            print("Could not find Sign In button.")
            return False
        try:
            submit.click(); time.sleep(random.uniform(5, 8))
        except Exception:
            pass

        if "captcha" in driver.page_source.lower():
            wait_for_manual_captcha()

        driver.get("https://www.redbubble.com/portfolio/images/new")
        time.sleep(random.uniform(3, 5))
        # If blocked by Cloudflare/Turnstile, prompt manual solve
        if is_cloudflare_challenge(driver.page_source):
            print("Cloudflare/Turnstile challenge detected on upload page. Please solve it in the opened browser window.")
            wait_for_manual_captcha()
            # Give time to complete; wait up to 2 minutes for the actual page to load
            end = time.time() + 120
            while time.time() < end:
                if not is_cloudflare_challenge(driver.page_source):
                    break
                time.sleep(2)
            time.sleep(2)
        # Snapshot upload page for debugging
        try:
            with open(os.path.join("logs", "upload_page.html"), "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            driver.save_screenshot(os.path.join("logs", "upload_page.png"))
        except Exception:
            pass

        # Some variants require clicking a button to reveal the file input
        if not find_element_deep(driver, [(By.XPATH, "//input[@type='file']"), (By.CSS_SELECTOR, "input[type='file']")], overall_timeout=3):
            try:
                reveal_btn = find_element_deep(driver, [
                    (By.XPATH, "//button[contains(., 'Upload new work') or contains(., 'Upload image') or contains(., 'Upload')]") ,
                    (By.XPATH, "//a[contains(., 'Upload new work') or contains(., 'Upload image') or contains(., 'Upload')]") ,
                    (By.CSS_SELECTOR, "label[for*='upload'], label[for*='media']"),
                ], overall_timeout=5)
                if reveal_btn:
                    reveal_btn.click(); time.sleep(1.0)
            except Exception:
                pass

        # Retry locating file input with a few attempts in case the UI loads slowly
        file_input = None
        for _ in range(5):
            file_input = find_element_deep(driver, [
                (By.XPATH, "//input[@type='file']"), (By.CSS_SELECTOR, "input[type='file']")
            ], overall_timeout=8)
            if file_input:
                break
            time.sleep(2)
        if not file_input:
            print("Could not find file upload input.")
            return False
        file_input.send_keys(os.path.abspath(image_path))
        time.sleep(random.uniform(10, 14))

        if "captcha" in driver.page_source.lower():
            wait_for_manual_captcha()

        title_input = find_element_deep(driver, [
            (By.NAME, "title"), (By.CSS_SELECTOR, "input[name='title']")
        ], overall_timeout=12)
        if title_input:
            try:
                title_input.clear(); title_input.send_keys(title)
            except Exception:
                pass

        tags_input = find_element_deep(driver, [
            (By.NAME, "tags"), (By.CSS_SELECTOR, "input[name='tags']"), (By.CSS_SELECTOR, "textarea[name='tags']")
        ], overall_timeout=8)
        if tags_input:
            try:
                tags_input.clear(); tags_input.send_keys(tags)
            except Exception:
                pass

        desc_input = find_element_deep(driver, [
            (By.NAME, "description"), (By.CSS_SELECTOR, "textarea[name='description']")
        ], overall_timeout=8)
        if desc_input:
            try:
                desc_input.clear(); desc_input.send_keys(description)
            except Exception:
                pass

        rights = find_element_deep(driver, [
            (By.NAME, "rightsDeclaration"), (By.CSS_SELECTOR, "input[name='rightsDeclaration']")
        ], overall_timeout=5)
        if rights:
            try:
                if not rights.is_selected():
                    rights.click()
            except Exception:
                pass

        save = find_element_deep(driver, [
            (By.XPATH, "//button[contains(., 'Save work') or contains(., 'Save')]|//a[contains(., 'Save work') or contains(., 'Save')]") ,
            (By.CSS_SELECTOR, "button[type='submit']")
        ], overall_timeout=20)
        if not save:
            print("Could not find Save button.")
            return False
        try:
            save.click(); time.sleep(random.uniform(8, 12))
        except Exception:
            pass

        success = True
    except (NoSuchElementException, TimeoutException, WebDriverException) as e:
        log_error("Redbubble Upload", f"{image_path}: {e}")
        print(f"Upload error for {image_path}: {e}")
    finally:
        driver.quit()
    return success


if __name__ == "__main__":
    if not REDBUBBLE_EMAIL or not REDBUBBLE_PASSWORD:
        print("Redbubble credentials not found. Set REDBUBBLE_EMAIL and REDBUBBLE_PASSWORD in .env or env vars.")
        raise SystemExit(1)
    else:
        print("Credentials loaded from environment/.env: OK (email present, password present)")

    if not os.path.exists(GENERATED_DIR):
        print("No images to upload.")
        raise SystemExit(0)

    themes_file = "prompts/themes.txt"
    if not os.path.exists(themes_file):
        print("No prompts/themes.txt found.")
        raise SystemExit(0)

    with open(themes_file, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    if not lines:
        print("No prompts found in themes.txt.")
        raise SystemExit(0)

    theme = lines[-1]
    img_name = f"{theme.replace(' ', '_')}_cut.png"
    img_path = os.path.join(GENERATED_DIR, img_name)
    if not os.path.exists(img_path):
        print(f"Image not found for prompt: {theme}")
        raise SystemExit(0)

    title = theme.title()
    tags = ", ".join(theme.split())
    description = f"Unique AI-generated design: {theme}"

    ok = upload_design(img_path, title, tags, description)
    if ok:
        with open(themes_file, "w", encoding="utf-8") as f:
            for l in lines[:-1]:
                f.write(l + "\n")
        print(f"Prompt '{theme}' removed from themes.txt after successful upload.")
    else:
        print(f"Upload failed for prompt: {theme}. Prompt not removed.")