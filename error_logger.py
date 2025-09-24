import datetime
import os

LOG_PATH = os.path.join("logs", "error_log.txt")

def log_error(context, error_message):
    timestamp = datetime.datetime.now().isoformat()
    # Ensure logs directory exists
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as log:
        log.write(f"{timestamp} | {context} | {error_message}\n")