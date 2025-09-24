#!/bin/bash
# Run the full workflow: generate prompt, generate image, process PNG, upload to Redbubble

set -e

# Activate venv (if not already active)
source /Users/Turtle/redbubble/.venv/bin/activate

# Step 1: Generate a unique funny prompt and append to themes.txt
/Users/Turtle/redbubble/.venv/bin/python /Users/Turtle/redbubble/generate_funny_prompts.py

# Step 2: Generate image for the newest prompt
/Users/Turtle/redbubble/.venv/bin/python /Users/Turtle/redbubble/generate_images.py

# Step 3: (image_utils is called by generate_images.py for background removal)
# No separate step needed

# Step 4: Upload finalized PNG and remove prompt from themes.txt if successful
/Users/Turtle/redbubble/.venv/bin/python /Users/Turtle/redbubble/upload_redbubble.py
