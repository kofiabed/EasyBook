"""Authentication and role checks for protected API routes."""

from functools import wraps

from flask import current_app, g, jsonify, request
from supabase_auth.errors import AuthApiError

from app.services.supabase_service import verify_user


def require_user(admin=False):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            authorization = request.headers.get("Authorization", "")
            if not authorization.startswith("Bearer "):
                return jsonify({"error": "Sign in to continue."}), 401
            try:
                profile = verify_user(authorization[7:])
            except AuthApiError:
                profile = None
            except Exception:
                current_app.logger.exception("Supabase profile verification failed")
                return jsonify({"error": "We could not verify your account with Supabase. Check the API connection and profile setup, then try again."}), 503
            if not profile:
                return jsonify({"error": "Your session is invalid or has expired."}), 401
            if admin and profile.get("role") != "admin":
                return jsonify({"error": "Administrator access is required."}), 403
            g.profile = profile
            g.access_token = authorization[7:]
            return view(*args, **kwargs)

        return wrapped

    return decorator
