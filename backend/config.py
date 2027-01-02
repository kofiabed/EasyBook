"""Backend configuration loaded from environment variables."""

import os


class Config:
    """Base application settings. Keep secrets in the environment."""

    SECRET_KEY = os.getenv("EASYBOOK_SECRET_KEY", "development-only-change-me")
    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "https://easy-book-snowy.vercel.app")
    SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET", "")
