import time
import requests
import os

def keep_alive():
    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        raise ValueError("Environment variable 'RENDER_EXTERNAL_URL' is not set.")

    while True:
        try:
            response = requests.get(url)
            print(f"Pinged {url}, status code: {response.status_code}")
        except Exception as e:
            print(f"Failed to ping {url}: {e}")
        time.sleep(600)  # Ping every 10 minutes

if __name__ == "__main__":
    keep_alive()