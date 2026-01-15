import argparse
import sys
from dotenv import load_dotenv
import os
import pandas as pd

from src.utils.logger import get_logger
from src.lib.file_handler import FileHandler
from src.lib.gdrive import EphemeralGDrive
from src.lib.snapchat_exporter import SnapMemoriesExtractor

from src.exceptions.app_exceptions import GDriveException


logger = get_logger()
load_dotenv()

PROGRESS_FILE = "temp/progress.txt"

def get_current_progress():
    progress = {}
    with open(os.path.join(os.getcwd(), PROGRESS_FILE), "r") as file:
        contents = file.readlines()
        for c in contents:
            key, value = c.split(",")
            progress[key.strip()] = value.strip()
    return progress


def download_link_iterator(df: pd.DataFrame):
    for _, row in df.iterrows():
        yield row["download_link"], row["is_get_request"], row["file_name"]


def run(upload_type: str, snap_file_path: str, destination_folder: str, clear_progress: bool = False):
    sme = SnapMemoriesExtractor(snap_file_path)
    fh = FileHandler(download_folder_path=destination_folder)
    ed = None
    if upload_type == 'GDRIVE':
        client_id = os.getenv("GDRIVE_CLIENT_ID", None)
        client_secret = os.getenv("GDRIVE_CLIENT_SECRET", None)
        if client_id is None or client_secret is None:
            raise GDriveException("GDRIVE client credentials not found")
        ed = EphemeralGDrive(client_id, client_secret)
    try:
        if upload_type == "GDRIVE":
            ed.authenticate()
            folder_id = ed.create_folder(destination_folder)
        if clear_progress: 
            with open(PROGRESS_FILE, 'r+') as f:
                # ... perform some logic ...
                f.truncate(0)      # Resize file to 0 bytes
                f.seek(0)          # Move the cursor back to the start
            progress = {}
        else:
            progress = get_current_progress()
        df = sme.preprocess_data_from_html_file()
        df = sme.mark_existing_files(df, progress)
        df = df[df["completed"] != True]
        for dl, igr, fn in download_link_iterator(df):
            try: 
                response = fh.fetch_response(dl, igr)
                fp, _ = fh.write_to_file(fn, response)
                if upload_type == "GDRIVE":
                    ed.upload_file(fp, folder_id)
                    fh.delete_file(fp)
                fh.update_progress(fn, fp)
            except Exception as e:
                logger.error(f"error handling file {fn} = {str(e)}")
                logger.info(f"skipping file due to errors")
            
    except Exception as e:
        logger.error(f"error running the main process {str(e)}")
    finally:
        if ed is not None:
            ed.revoke_session()


def main():
    parser = argparse.ArgumentParser(
        description="CLI tool for snap transfer."
    )

    # 1. Define Arguments
    parser.add_argument(
        "path", 
        help="Local path to the HTML file"
    )

    parser.add_argument(
        "folder_path",
        help="Gdrive folder or local folder path (will be used based on --upload flag)",
        default="temp"
    )
    parser.add_argument(
        "--upload", 
        action="store_true", 
        help="Upload file to gdrive"
    )

    parser.add_argument(
        "--clear_progress",
        action="store_true",
        help="start downloads afresh",
        default=False
    )

    args = parser.parse_args()
    upload_type = "GDRIVE" if args.upload else "FOLDER"
    run(upload_type, args.path, args.folder_path,  args.clear_progress)


if __name__ == "__main__":
    main()