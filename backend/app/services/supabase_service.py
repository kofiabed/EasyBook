"""Small Supabase data access layer used by the API routes."""

from flask import current_app
from supabase import create_client


def db(access_token=None):
    """Create a request-scoped client using the caller's JWT and RLS policies."""
    url = current_app.config["SUPABASE_URL"]
    anon_key = current_app.config["SUPABASE_ANON_KEY"]
    if not url or not anon_key:
        raise RuntimeError("Supabase URL and publishable key are required.")
    client = create_client(url, anon_key)
    if access_token:
        client.postgrest.auth(access_token)
    return client


def verify_user(access_token):
    """Verify the bearer token with Supabase Auth, then load its profile."""
    auth_client = db(access_token)
    result = auth_client.auth.get_user(access_token)
    auth_user = result.user
    if not auth_user:
        return None
    profile = auth_client.table("profiles").select("id,full_name,email,role").eq("id", auth_user.id).single().execute().data
    return profile


def list_appointments(access_token, customer_id=None):
    query = db(access_token).table("appointments").select("*,customer:profiles(full_name,email)").order("appointment_date").order("start_time")
    if customer_id:
        query = query.eq("customer_id", customer_id)
    return query.execute().data or []


def list_slots_for_date(access_token, date_value):
    rows = db(access_token).rpc("booked_slots_for_date", {"p_appointment_date": date_value}).execute().data or []
    return {row["start_time"][:5] for row in rows}


def create_booking(access_token, payload):
    return db(access_token).rpc("create_appointment", {
        "p_appointment_date": payload["appointment_date"],
        "p_start_time": payload["start_time"],
        "p_purpose": payload["purpose"],
        "p_notes": payload.get("notes", ""),
        "p_customer_id": payload["customer_id"],
    }).execute().data


def reschedule_booking(access_token, appointment_id, customer_id, date_value, start_time):
    return db(access_token).rpc("reschedule_appointment", {
        "p_appointment_id": appointment_id,
        "p_customer_id": customer_id,
        "p_appointment_date": date_value,
        "p_start_time": start_time,
    }).execute().data


def cancel_booking(access_token, appointment_id):
    return db(access_token).rpc("cancel_appointment", {"p_appointment_id": appointment_id}).execute().data


def complete_booking(access_token, appointment_id):
    return db(access_token).rpc("complete_appointment", {"p_appointment_id": appointment_id}).execute().data
