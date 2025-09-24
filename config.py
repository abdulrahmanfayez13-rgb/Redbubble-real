import os


def _load_dotenv_if_exists(path: str = ".env"):
	try:
		if not os.path.exists(path):
			return
		with open(path, "r", encoding="utf-8") as f:
			for line in f:
				line = line.strip()
				if not line or line.startswith("#") or "=" not in line:
					continue
				key, val = line.split("=", 1)
				key = key.strip()
				val = val.strip().strip('"').strip("'")
				os.environ.setdefault(key, val)
	except Exception:
		pass


# Load .env if present (optional)
_load_dotenv_if_exists()

# Read credentials from environment variables
REDBUBBLE_EMAIL = os.getenv("REDBUBBLE_EMAIL")
REDBUBBLE_PASSWORD = os.getenv("REDBUBBLE_PASSWORD")

GENERATED_DIR = "generated"
ERROR_LOG = os.path.join("logs", "error_log.txt")
UPLOAD_DELAY_SECONDS = 60  # You can randomize in main loop if desired