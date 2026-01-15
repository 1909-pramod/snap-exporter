import pandas as pd
import os
import mimetypes
import traceback
import re
from io import StringIO
from bs4 import BeautifulSoup

from ..exceptions.app_exceptions import SnapException
from ..utils.logger import get_logger

class SnapMemoriesExtractor:
    def __init__(self, html_file_path: str) -> None:
        self.html_file_path = html_file_path
        self.logger = get_logger()

    def _validate_file(self) -> None:
        if not os.path.exists(self.html_file_path):
            raise SnapException(f"File does not exist in path {self.html_file_path}")
        
        mime, _ = mimetypes.guess_type(self.html_file_path)
        if mime != "text/html":
            raise SnapException(f"File is not of type html {self.html_file_path}")

    def _extract_latitude_longitude(self, coordinates: str) -> tuple[float, float]:
        """
        Extracts lat/log from coordinate string following pattern 'Latitude, Longitude: number, number'
        """

        match = re.search(r"Latitude, Longitude: (-?\d+\.?\d*), (-?\d+\.?\d*)", coordinates)
        if not match:
            self.logger.warning(f"Invalid coordinate format: {coordinates}")
            lat, lon = 0.0, 0.0
        else:
            lat, lon = float(match.group(1)), float(match.group(2))
        return lat, lon

    def _read_file(self) -> tuple[pd.DataFrame, str]:
        try:
            with open(self.html_file_path, "r") as f:
                html_content = f.read()
                df = pd.read_html(StringIO(html_content))[0]
                return df, html_content
        except Exception as e:
            traceback.print_exception(e)
            raise SnapException(f"Error reading file content. File => {self.html_file_path}, Error => {str(e)}")
        
    def _apply_coords(self, df: pd.DataFrame) -> pd.DataFrame:
        def _apply(r): 
            lat, lon = self._extract_latitude_longitude(r["coordinates"])
            r["lat"] = lat
            r["lon"] = lon
            return r
        df = df.apply(_apply, axis=1)
        return df
        
    def _add_common_fileds(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.rename(columns={
            df.columns[0]: "timestamp_str",  # UTC-based time when media was captured
            df.columns[1]: "media_type",  # Image or Video
            df.columns[2]: "coordinates",  # Latitude, Longitude -40.0, 70.0
            df.columns[3]: "download_link",  # A button containing <a> with download link
        })
            
        # Converting timestamp string to long
        df["timestamp"] = df["timestamp_str"].apply(lambda ts_str: int(pd.to_datetime(ts_str, utc=True).timestamp() * 1000))

        # Updating media type
        df["media_type"] = df["media_type"].apply(lambda media_type: media_type.replace(' ', '_').lower())

        # Adding a new column for filename (without extension)
        df["file_name"] = df.apply(lambda r: f"{r['timestamp']}_{r['media_type']}", axis=1)

        # Adding file path column
        df["file_path"] = None

        # Adding is zip column
        df["is_zip"] = False

        # Adding a new column indicating whether file was extracted
        df["is_extracted"] = False

        df["completed"] = False

        return df

        
    def _extract_links(self, df: pd.DataFrame, html_content: str) -> pd.DataFrame:
        soup = BeautifulSoup(html_content, "html.parser")

        rows = soup.find("table").find("tbody").find_all("tr")
        data_rows = rows[1:]

        pattern = r"downloadMemories\('(.*?)', this, (true|false)\);"

        extracted_links, extracted_booleans = [], []

        for row in data_rows:
            a_tag = row.find("a", onclick=True)
            if a_tag and "onclick" in a_tag.attrs:
                onclick_content = a_tag["onclick"]
                match = re.search(pattern, onclick_content)
                if match:
                    extracted_links.append(match.group(1))
                    # Convert the extracted string boolean ("true" or "false") to a Python boolean
                    extracted_booleans.append(match.group(2) == "true")
                else:
                    extracted_links.append(None)
                    extracted_booleans.append(None)
            else:
                extracted_links.append(None)
                extracted_booleans.append(None)

        df["download_link"] = extracted_links
        df["is_get_request"] = extracted_booleans
        return df
    
    def preprocess_data_from_html_file(self) -> pd.DataFrame:
        self._validate_file()
        (df, html_content) = self._read_file()
        df = self._add_common_fileds(df)
        df = self._apply_coords(df)
        df = self._extract_links(df, html_content)
        return df
    
    
    def mark_existing_files(self, df: pd.DataFrame, existing_files: dict[str, str]):
        if len(existing_files.keys()) == 0:
            return df

        for i, row in df.iterrows():
            file_name = row["file_name"]
            if file_name in existing_files:
                file_path = existing_files[file_name]
                base_file_path = os.path.basename(file_path)
                _, extension = os.path.splitext(base_file_path)

                # Updating dataframe from already downloaded information
                df.loc[i, "file_path"] = file_path
                df.loc[i, "is_zip"] = extension == ".zip"
                df.loc[i, "is_extracted"] = "extracted" in file_name
                df.loc[i, "completed"] = True

                self.logger.info(f"Skipping row {i}: File already downloaded: '{base_file_path}'")
        return df

            