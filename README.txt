# Redbubble AI Art Automation Bot

This project automates the process of generating AI-powered PNG designs and uploading them to Redbubble, with safety, error logging, and anti-bot detection techniques.

## Features

- Reads themes from a prompt file and generates images using OpenAI DALL-E
- Filters prompts to avoid branded/copyrighted content
- Ensures output images are PNG with transparency
- Detailed error logging for troubleshooting
- Uploads designs to Redbubble using Selenium, with upload delay and manual CAPTCHA handling

## Setup

1. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

2. **Set up your environment variables:**
   Create a `.env` file in your project root with:
   ```
   OPENAI_API_KEY=your_openai_key
   REDBUBBLE_EMAIL=your_email
   REDBUBBLE_PASSWORD=your_password
   ```

3. **Add your themes:**
   Edit `../prompts/themes.txt` with your desired animal or design themes.

4. **Generate images:**
   ```
   python scripts/generate_images.py
   ```

5. **Upload to Redbubble:**
   ```
   python scripts/upload_redbubble.py
   ```

## Notes

- **CAPTCHA:** If Redbubble shows a CAPTCHA, the script will pause and ask you to solve it manually.
- **Product toggling:** You may need to manually adjust product toggles/rights checkboxes in the Selenium script for full hands-off automation.
- **Delays:** Randomized delays between uploads help avoid detection.
- **Logs:** Review `../logs/error_log.txt` for any failures.

---