import os
import requests
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

from ..exceptions.app_exceptions import GDriveException
from ..utils.logger import get_logger

class EphemeralGDrive:
    def __init__(self, client_id, client_secret):
        self.scopes = ['https://www.googleapis.com/auth/drive.file']
        self.service = None
        self.creds = None
        self.logger = get_logger()
        
        # Define the client configuration dynamically
        self.client_config = {
            "installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"]
            }
        }

    def authenticate(self):
        """Triggers the CLI/Browser OAuth flow."""
        self.logger.info("\n--- Initializing Authentication ---")
        flow = InstalledAppFlow.from_client_config(
            self.client_config, 
            scopes=self.scopes
        )
        
        # Forces the user to login and approve every time
        self.creds = flow.run_local_server(
            port=0, 
            authorization_prompt_message="Open this URL to login: {url}",
            success_message="Authentication successful! You can close this window."
        )
        self.service = build('drive', 'v3', credentials=self.creds)
        self.logger.info("✅ Authenticated as user.\n")

    def upload_file(self, file_path, folder_id=None):
        """Uploads a file to Google Drive."""
        if not self.service:
            raise GDriveException("Service not authenticated. Call authenticate() first.")

        file_name = os.path.basename(file_path)
        file_metadata = {'name': file_name}
        
        if folder_id:
            file_metadata['parents'] = [folder_id]

        media = MediaFileUpload(file_path, resumable=True)
        
        self.logger.info(f"Uploading '{file_name}'...")
        file = self.service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        ).execute()
        
        self.logger.info(f"✅ Upload Complete. File ID: {file.get('id')}")
        return file.get('id')
    
    def create_folder(self, folder_name):
        """Creates a folder and returns its ID."""
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }

        folder = self.service.files().create(
            body=file_metadata,
            fields='id'
        ).execute()
        
        self.logger.info(f"📁 Created Folder: '{folder_name}' (ID: {folder.get('id')})")
        return folder.get('id')

    def revoke_session(self):
        """Invalidates the token and clears the local session."""
        if self.creds and self.creds.token:
            self.logger.info("\n--- Revoking Session ---")
            revoke_url = 'https://oauth2.googleapis.com/revoke'
            params = {'token': self.creds.token}
            headers = {'content-type': 'application/x-www-form-urlencoded'}
            
            response = requests.post(revoke_url, params=params, headers=headers)
            
            if response.status_code == 200:
                self.logger.info("🔒 Token revoked successfully. User logged out.")
            else:
                self.logger.info("⚠️ Token revocation failed (it may have already expired).")
            
            # Wipe local variables
            self.creds = None
            self.service = None
        else:
            self.logger.info("No active session to revoke.")