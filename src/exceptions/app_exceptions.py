class AppException(Exception):
    def __init__(self, error_type: str, error: str) -> None:
        super().__init__(f"Application error for {error_type}. Failed with error {error}")


class SnapException(AppException):
    def __init__(self, error: str) -> None:
        super().__init__("SNAPCHAT", error)

class GDriveException(AppException):
    def __init__(self, error) -> None:
        super().__init__("GDRIVE", error)