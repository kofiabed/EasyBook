"""Admin appointment and customer endpoints."""

from flask import Blueprint, current_app, g, jsonify, request
from postgrest.exceptions import APIError

from app.services.supabase_service import cancel_booking, complete_booking, db, list_appointments
from app.utils.auth import require_user

admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/appointments")
@require_user(admin=True)
def appointments():
    query = request.args.get("q", "").strip().lower()
    status = request.args.get("status")
    values = list_appointments(g.access_token)
    if status:
        values = [row for row in values if row["status"] == status]
    if query:
        values = [row for row in values if query in " ".join([str(row.get("booking_reference", "")), str(row.get("purpose", "")), str((row.get("customer") or {}).get("full_name", "")), str((row.get("customer") or {}).get("email", ""))]).lower()]
    return jsonify({"appointments": values})


@admin_bp.get("/customers")
@require_user(admin=True)
def customers():
    result = db(g.access_token).table("profiles").select("id,full_name,email,role,created_at").eq("role", "customer").order("created_at", desc=True).execute()
    return jsonify({"customers": result.data or []})


@admin_bp.patch("/appointments/<appointment_id>/cancel")
@require_user(admin=True)
def cancel_appointment(appointment_id):
    try:
        result = cancel_booking(g.access_token, appointment_id)
    except APIError:
        current_app.logger.exception("Supabase rejected admin appointment cancellation")
        return jsonify({"error": "We could not cancel this appointment. Refresh the page and try again."}), 502
    except Exception:
        current_app.logger.exception("Admin appointment cancellation failed")
        return jsonify({"error": "The cancellation service is unavailable. Please try again shortly."}), 503
    if not result:
        return jsonify({"error": "This appointment cannot be cancelled."}), 404
    return jsonify({"appointment": result})


@admin_bp.patch("/appointments/<appointment_id>/complete")
@require_user(admin=True)
def mark_appointment_completed(appointment_id):
    try:
        result = complete_booking(g.access_token, appointment_id)
    except APIError:
        current_app.logger.exception("Supabase rejected admin appointment completion")
        return jsonify({"error": "We could not complete this appointment. Refresh the page and try again."}), 502
    except Exception:
        current_app.logger.exception("Admin appointment completion failed")
        return jsonify({"error": "The completion service is unavailable. Please try again shortly."}), 503
    if not result:
        return jsonify({"error": "This appointment cannot be marked completed."}), 404
    return jsonify({"appointment": result})


