"""Customer booking and appointment management endpoints."""

from datetime import date, datetime, time, timedelta

from flask import Blueprint, current_app, g, jsonify, request
from postgrest.exceptions import APIError

from app.services.supabase_service import cancel_booking, create_booking, list_appointments, list_slots_for_date, reschedule_booking
from app.utils.auth import require_user

appointments_bp = Blueprint("appointments", __name__)
SLOT_MINUTES = 30
OPEN = time(9, 0)
CLOSE = time(17, 0)
BREAK_START = time(12, 0)
BREAK_END = time(13, 0)


@appointments_bp.get("/me")
@require_user()
def me():
    return jsonify({"profile": g.profile})


def parse_booking_time(date_value, time_value):
    try:
        day = date.fromisoformat(date_value)
        start = time.fromisoformat(time_value)
    except (TypeError, ValueError):
        raise ValueError("Choose a valid appointment date and time.")
    if day < date.today():
        raise ValueError("Appointments cannot be booked in the past.")
    if day.weekday() > 4:
        raise ValueError("Appointments are available Monday through Friday.")
    end = (datetime.combine(day, start) + timedelta(minutes=SLOT_MINUTES)).time()
    if start < OPEN or end > CLOSE or start >= BREAK_START and start < BREAK_END:
        raise ValueError("That time is outside our available appointment hours.")
    minute_of_day = start.hour * 60 + start.minute
    if start.second or start.microsecond or (minute_of_day - 9 * 60) % SLOT_MINUTES:
        raise ValueError("Choose one of the available 30 minute appointment times.")
    return day, start


@appointments_bp.get("/availability")
@require_user()
def availability():
    date_value = request.args.get("date", "")
    try:
        day, _ = parse_booking_time(date_value, "09:00")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    taken = list_slots_for_date(g.access_token, day.isoformat())
    values = []
    cursor = datetime.combine(day, OPEN)
    while cursor.time() < CLOSE:
        start = cursor.time()
        end = (cursor + timedelta(minutes=SLOT_MINUTES)).time()
        if not (start >= BREAK_START and start < BREAK_END) and end <= CLOSE:
            value = start.strftime("%H:%M")
            values.append({"time": value, "available": value not in taken})
        cursor += timedelta(minutes=SLOT_MINUTES)
    return jsonify({"date": day.isoformat(), "slots": values})


@appointments_bp.get("/appointments")
@require_user()
def my_appointments():
    return jsonify({"appointments": list_appointments(g.access_token, g.profile["id"])})


@appointments_bp.post("/appointments")
@require_user()
def book():
    data = request.get_json(silent=True) or {}
    try:
        day, start = parse_booking_time(data.get("appointment_date"), data.get("start_time"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    purpose = str(data.get("purpose", "")).strip()
    notes = str(data.get("notes", "")).strip()
    if not purpose or len(purpose) > 120 or len(notes) > 1000:
        return jsonify({"error": "Enter an appointment purpose and keep notes under 1000 characters."}), 400
    try:
        result = create_booking(g.access_token, {"appointment_date": day.isoformat(), "start_time": start.isoformat(timespec="minutes"), "purpose": purpose, "notes": notes, "customer_id": g.profile["id"]})
    except APIError as error:
        if "active_slot_unique" in str(error) or "23505" in str(error):
            return jsonify({"error": "Sorry, this appointment slot has just been booked. Please select another available time."}), 409
        return jsonify({"error": "We could not save your appointment. Please try again."}), 400
    return jsonify({"appointment": result}), 201


@appointments_bp.patch("/appointments/<appointment_id>/cancel")
@require_user()
def cancel(appointment_id):
    try:
        result = cancel_booking(g.access_token, appointment_id)
    except APIError:
        current_app.logger.exception("Supabase rejected customer appointment cancellation")
        return jsonify({"error": "We could not cancel this appointment. Refresh the page and try again."}), 502
    except Exception:
        current_app.logger.exception("Customer appointment cancellation failed")
        return jsonify({"error": "The cancellation service is unavailable. Please try again shortly."}), 503
    if not result:
        return jsonify({"error": "This appointment cannot be cancelled."}), 404
    return jsonify({"appointment": result})


@appointments_bp.patch("/appointments/<appointment_id>/reschedule")
@require_user()
def reschedule(appointment_id):
    data = request.get_json(silent=True) or {}
    try:
        day, start = parse_booking_time(data.get("appointment_date"), data.get("start_time"))
        result = reschedule_booking(g.access_token, appointment_id, g.profile["id"], day.isoformat(), start.isoformat(timespec="minutes"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except APIError as error:
        if "active_slot_unique" in str(error) or "23505" in str(error):
            return jsonify({"error": "Sorry, this appointment slot has just been booked. Please select another available time."}), 409
        return jsonify({"error": "We could not reschedule this appointment."}), 400
    if not result:
        return jsonify({"error": "This appointment cannot be rescheduled."}), 404
    return jsonify({"appointment": result})
