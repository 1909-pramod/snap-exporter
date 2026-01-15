import time
import requests
import re 
import os

from .logger import get_logger

def retry(max_retries=3, delay=1, exceptions=(Exception,)):
    """Decorator to retry on exception"""
    logging = get_logger()
    def decorator(func):
        def wrapper(*args, **kwargs):
            attempts = 0
            while attempts < max_retries:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    attempts += 1
                    logging.warning(f"Attempt {attempts} failed: {e}. Retrying in {delay} seconds...")
                    time.sleep(delay)
            raise Exception(f"Function {func.__name__} failed after {max_retries} attempts.")

        return wrapper

    return decorator

def get_extension(response: requests.Response) -> str:
    """Determine file extension"""

    # The server often suggests the filename in the Content-Disposition header.
    content_disp = response.headers.get("Content-Disposition")
    extension = ""

    if content_disp:
        # Attempt to extract file name from header
        match = re.search(r'filename="?([^"]+)"?', content_disp)
        if match:
            base_file_path = match.group(1)
            # Extract extension from base file path
            _, extension = os.path.splitext(base_file_path)
            extension = extension.lower() if extension else ".dat"

    return extension
    