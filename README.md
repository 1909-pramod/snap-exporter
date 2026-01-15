# Snap Transfer CLI

A secure, ephemeral command-line interface for managing file transfers. This tool allows you to move files to local directories or upload them to **Google Drive** with session-based authentication that automatically logs you out after the task is complete.

---

## 🚀 Features
* **Secure OAuth2 Flow:** No permanent tokens stored. The app revokes access immediately after the task.
* **Dual Mode:** Supports both `GDRIVE` and `FOLDER` (local) transfer types.
* **Environment Configuration:** Uses `.env` for API keys to prevent accidental credential leaks.
* **Progress Management:** Includes a flag to reset transfer states for fresh runs.

---

## 🛠 Prerequisites

1.  **Google Cloud Project:** Create a project in the [Google Cloud Console](https://console.cloud.google.com/).
2.  **Enable Drive API:** Go to "Library" and enable the **Google Drive API**.
3.  **OAuth Credentials:** * Configure the "OAuth Consent Screen" as **External**.
    * Add your email to **Test Users**.
    * Create **OAuth 2.0 Client ID** (Type: *Desktop App*).
4.  **Install poetry**
5.  **Local Environment:**
    ```bash
    poetry install
    ```

---

## ⚙️ Configuration (.env)

Create a `.env` file in your project root. This allows the script to identify itself to Google without a `credentials.json` file.

```text
GDRIVE_CLIENT_ID=your-unique-id.apps.googleusercontent.com
GDRIVE_CLIENT_SECRET=your-private-secret-key
```

## 💻 Usage

The tool is designed to be used directly from the command line. It uses a positional argument structure combined with optional flags to determine the transfer logic.

### 1. Upload to Google Drive
When the `--upload` flag is used, the `folder_path` argument is treated as a **Google Drive Folder ID**. This triggers the OAuth2 browser authentication flow.

```bash
# General Syntax
python main.py [LOCAL_FILE_PATH] [GDRIVE_FOLDER_ID] --upload

# Example: Uploading a report
python main.py "./report.html" "1ABC_ExampleFolderID_XYZ" --upload
```
### 2. Download to local system
If the --upload flag is omitted, the tool treats the folder_path as a Local Directory. No authentication is required for this mode.

```bash
# General Syntax
python main.py [LOCAL_FILE_PATH] [LOCAL_DESTINATION_PATH]

# Example: Moving a report to a local backup folder
python main.py "./report.html" "./backups/internal"
```

### 3. Resetting Progress
Use the --clear_progress flag to ignore any previously saved states and start the transfer fresh.

```bash
python main.py "./data.html" "1ABC_FolderID" --upload --clear_progress
```