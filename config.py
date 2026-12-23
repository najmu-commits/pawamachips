import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from .env file if it exists
load_dotenv(os.path.join(BASE_DIR, ".env"))

class Config:
    """Base configuration for PAWA MACHIPS Web Application."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "pawa_machips_secure_dev_key_2026_tz")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB max upload
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    # Database Configuration (Aiven MySQL / SQLite fallback)
    # 1. Full connection URI from Aiven (e.g. mysql://avnadmin:pass@host:port/defaultdb?ssl-mode=REQUIRED)
    MYSQL_URI = os.environ.get("MYSQL_URI") or os.environ.get("DATABASE_URL") or os.environ.get("AIVEN_MYSQL_URI")

    # 2. Or individual Aiven connection parameters:
    MYSQL_HOST = os.environ.get("MYSQL_HOST") or os.environ.get("AIVEN_MYSQL_HOST")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT") or os.environ.get("AIVEN_MYSQL_PORT") or 3306)
    MYSQL_USER = os.environ.get("MYSQL_USER") or os.environ.get("AIVEN_MYSQL_USER") or "avnadmin"
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD") or os.environ.get("AIVEN_MYSQL_PASSWORD") or ""
    MYSQL_DB = os.environ.get("MYSQL_DB") or os.environ.get("AIVEN_MYSQL_DB") or "defaultdb"
    MYSQL_SSL_CA = os.environ.get("MYSQL_SSL_CA") or os.environ.get("AIVEN_CA_CERT_PATH")

    # Flag to determine active backend
    USE_MYSQL = bool(MYSQL_URI or MYSQL_HOST)

    # Kilakona SMS Gateway Configuration (https://messaging.kilakona.co.tz/)
    KILAKONA_API_KEY = os.environ.get("KILAKONA_API_KEY")
    KILAKONA_API_SECRET = os.environ.get("KILAKONA_API_SECRET")
    KILAKONA_SENDER_ID = os.environ.get("KILAKONA_SENDER_ID", "PAWACHIPS")
    KILAKONA_CALLBACK_URL = os.environ.get("KILAKONA_CALLBACK_URL", "")

    # Beem Africa SMS Gateway (Alternative fallback)
    BEEM_API_KEY = os.environ.get("BEEM_API_KEY")
    BEEM_SECRET_KEY = os.environ.get("BEEM_SECRET_KEY")
    BEEM_SENDER_ID = os.environ.get("BEEM_SENDER_ID", "PAWACHIPS")

    # Local SQLite fallback for testing or offline development
    # Database storage directory
    if os.environ.get("VERCEL"):
        RUNTIME_DIR = "/tmp/pawamachips"
    else:
        RUNTIME_DIR = BASE_DIR
    
    DATABASE_PATH = os.path.join(
        RUNTIME_DIR, "instance", "database.db"
    )

    # Restaurant Branding & Defaults
    RESTAURANT_NAME = "PAWA MACHIPS"
    RESTAURANT_TAGLINE = "Chakula Kitamu. Ladha Halisi. Huduma ya Haraka"
    CURRENCY = "TSh"
    PHONE_NUMBER = "+255 676 268 626"
    EMAIL = "pawamachips@gmail.com"
    LOCATION = "Nanyani Road, Mpapura, Mtwara, Tanzania"
    OPENING_HOURS = "Monday - Sunday: 10:00 AM - 00:30 PM"

    # Valid Order Statuses
    ORDER_STATUSES = [
        "Pending",
        "Confirmed",
        "Preparing",
        "Ready",
        "Out for Delivery",
        "Completed",
        "Cancelled"
    ]
