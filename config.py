"""
Configuration settings for the Photo Search Bot.
"""
import os
from dataclasses import dataclass
from typing import List

@dataclass
class BotConfig:
    """Bot configuration settings."""
    
    # Telegram settings
    telegram_token: str
    webhook_url: str = None
    
    # Google Cloud settings
    gcp_project_id: str
    gcs_bucket_name: str
    credentials_path: str
    
    # Database settings
    firestore_collection: str = "photo_metadata"
    
    # Bot behavior settings
    max_photo_size_mb: int = 20
    supported_formats: List[str] = None
    debug_mode: bool = False
    
    # Search settings
    max_search_results: int = 5
    similarity_threshold: float = 0.3
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']
    
    @classmethod
    def from_env(cls) -> 'BotConfig':
        """Create configuration from environment variables."""
        return cls(
            telegram_token=os.getenv('TELEGRAM_TOKEN'),
            webhook_url=os.getenv('TELEGRAM_WEBHOOK_URL'),
            gcp_project_id=os.getenv('GCP_PROJECT_ID'),
            gcs_bucket_name=os.getenv('GCS_BUCKET_NAME'),
            credentials_path=os.getenv('GOOGLE_APPLICATION_CREDENTIALS'),
            firestore_collection=os.getenv('FIRESTORE_COLLECTION', 'photo_metadata'),
            max_photo_size_mb=int(os.getenv('MAX_PHOTO_SIZE_MB', 20)),
            supported_formats=os.getenv('SUPPORTED_FORMATS', 'jpg,jpeg,png,gif,bmp,webp').split(','),
            debug_mode=os.getenv('DEBUG_MODE', 'False').lower() == 'true',
        )