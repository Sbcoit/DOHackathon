from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path

# Get the backend directory path
BACKEND_DIR = Path(__file__).parent
ENV_FILE = BACKEND_DIR / ".env"
DB_DIR = BACKEND_DIR / "db"
DB_FILE = DB_DIR / "database.db"

# Ensure db directory exists
DB_DIR.mkdir(parents=True, exist_ok=True)

# Use absolute path for database
# SQLite URLs: sqlite:///absolute/path (3 slashes total)
# For absolute paths, SQLAlchemy handles the leading slash correctly
db_path_abs = DB_FILE.absolute()
DATABASE_URL = f"sqlite:///{db_path_abs}"

class Settings(BaseSettings):
    gradient_agent_endpoint: str = ""
    gradient_agent_access_key: str = ""
    groq_api_key: str = ""
    gemini_api_key: str = ""
    database_url: str = DATABASE_URL
    agent_name: str = "ShadowBid"  # Name of the negotiation agent
    
    class Config:
        env_file = str(ENV_FILE) if ENV_FILE.exists() else ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Convert relative database paths to absolute
        # SQLite URLs: sqlite:////absolute/path (4 slashes for absolute on Unix)
        if self.database_url:
            if self.database_url.startswith('sqlite:///./'):
                # Relative path - convert to absolute
                relative_path = self.database_url.replace('sqlite:///./', '')
                # Resolve relative to backend directory
                abs_path = (BACKEND_DIR / relative_path).resolve()
                # Use 4 slashes for absolute paths: sqlite:////absolute/path
                self.database_url = f"sqlite:///{abs_path}"
            elif self.database_url.startswith('sqlite:///') and not Path(self.database_url.replace('sqlite:///', '')).is_absolute():
                # Another relative path format
                relative_path = self.database_url.replace('sqlite:///', '')
                abs_path = (BACKEND_DIR / relative_path).resolve()
                self.database_url = f"sqlite:///{abs_path}"


settings = Settings()
