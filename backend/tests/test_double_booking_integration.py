"""Live API test for two separate customers racing for one open slot.

Set Supabase URL, anon key, and the generated demo password, run the Flask API,
then execute `pytest -q`. The test is skipped when integration settings are
not configured.
"""

from concurrent.futures import ThreadPoolExecutor
import os
from datetime import date, timedelta

import pytest
import requests
from dotenv import load_dotenv

load_dotenv()

API = os.getenv("EASYBOOK_API_URL", "http://127.0.0.1:5000/api")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
EMAIL_A = os.getenv("EASYBOOK_CUSTOMER_A_EMAIL", "jordan@example.com")
EMAIL_B = os.getenv("EASYBOOK_CUSTOMER_B_EMAIL", "amara@example.com")
PASSWORD = os.getenv("EASYBOOK_DEMO_PASSWORD")


def next_weekday():
    day = date.today() + timedelta(days=1)
    while day.weekday() > 4:
        day += timedelta(days=1)
    return day.isoformat()


@pytest.mark.skipif(not SUPABASE_URL or not SUPABASE_ANON_KEY or not PASSWORD, reason="Set Supabase URL, anon key, and the generated demo password")
def test_two_customers_cannot_confirm_the_same_slot():
    def login(email):
        response = requests.post(f"{SUPABASE_URL}/auth/v1/token?grant_type=password", headers={"apikey": SUPABASE_ANON_KEY}, json={"email": email, "password": PASSWORD}, timeout=15)
        assert response.status_code == 200, response.text
        return response.json()["access_token"]

    token_a, token_b = login(EMAIL_A), login(EMAIL_B)
    day = next_weekday()
    headers_a = {"Authorization": f"Bearer {token_a}"}
    available = requests.get(f"{API}/availability", params={"date": day}, headers=headers_a, timeout=15)
    assert available.status_code == 200, available.text
    free_slot = next((slot["time"] for slot in available.json()["slots"] if slot["available"]), None)
    assert free_slot, "No free test slot exists for the next weekday."

    def book(token):
        return requests.post(f"{API}/appointments", headers={"Authorization": f"Bearer {token}"}, json={"appointment_date": day, "start_time": free_slot, "purpose": "Double booking integration check", "notes": "temporary test booking"}, timeout=20)

    with ThreadPoolExecutor(max_workers=2) as pool:
        tokens = [token_a, token_b]
        responses = list(pool.map(book, tokens))

    assert sorted(response.status_code for response in responses) == [201, 409]
    winner = next(response for response in responses if response.status_code == 201)
    appointment_id = winner.json()["appointment"]["id"]
    winner_token = tokens[responses.index(winner)]
    try:
        assert "just been booked" in next(response for response in responses if response.status_code == 409).json()["error"]
    finally:
        requests.patch(f"{API}/appointments/{appointment_id}/cancel", headers={"Authorization": f"Bearer {winner_token}"}, timeout=15)
