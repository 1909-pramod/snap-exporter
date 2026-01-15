import requests
import os

from ..utils.utils import get_extension, retry
from ..utils.logger import get_logger

MAX_RETRIES = 3
DOWNLOAD_DELAYS_SEC = 2


class FileHandler:
    def __init__(self, download_folder_path: str = "temp", progress_tracker_file: str = "temp/progress.txt") -> None:
        self.download_folder_path = os.path.join(os.getcwd(), download_folder_path)
        os.makedirs(self.download_folder_path, exist_ok=True)
        self.progress_tracker_file = progress_tracker_file
        self.logger = get_logger()

    @retry(max_retries=MAX_RETRIES, delay=DOWNLOAD_DELAYS_SEC)
    def fetch_response(self, download_link: str, is_get_request: bool) -> requests.Response:
        """Fetches response from the URL"""
        # Determine Request Method
        if is_get_request:
            # Corresponds to JS GET request with custom headers
            headers = {"X-Snap-Route-Tag": "mem-dmd", "User-Agent": "Mozilla/5.0"}
            response = requests.get(download_link, headers=headers, stream=True)
        else:
            # Corresponds to JS POST request
            # Split URL into base and parameters
            url_parts = download_link.split("?", 1)
            base_url = url_parts[0]
            payload = url_parts[1] if len(url_parts) > 1 else ""

            # The JS code uses application/x-www-form-urlencoded and sends parameters as body
            headers = {"Content-type": "application/x-www-form-urlencoded", "User-Agent": "Mozilla/5.0"}
            response = requests.post(base_url, data=payload, headers=headers, stream=True)

        # Handle response
        response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)
        return response
    
    def write_to_file(self, file_name: str, response: requests.Response) -> tuple[str, bool]:
        extension = get_extension(response)
        is_zip = extension == ".zip"
        base_file_path = f"{file_name}{extension}"
        file_path = os.path.join(self.download_folder_path, base_file_path)
        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return file_path, is_zip
    
    def delete_file(self, file_path: str):
        if os.path.exists(file_path):
            os.remove(file_path)
            self.logger.info(f"file cleared. Cleanup done {file_path}")
            return
        self.logger.info(f"file does not exist in path {file_path}, skipping cleanup")

    def update_progress(self, file_name: str, file_path: str):
        with open(self.progress_tracker_file, "a") as f:
            f.write(f"\n{file_name},{file_path}")
            self.logger.info("updated progress successfully")