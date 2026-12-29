from datetime import date, timedelta

import pytest

from app import create_app
from app.routes.appointments import parse_booking_time


@pytest.fixture
def client():
    return create_app({"TESTING": True, "FRONTEND_ORIGIN": "http://localhost:5173"}).test_client()


def next_weekday():
    day = date.today() + timedelta(days=1)
    while day.weekday() > 4:
        day += timedelta(days=1)
    return day.isoformat()


def test_health_route(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_customer_appointments_require_authentication(client):
    response = client.get("/api/appointments")
    assert response.status_code == 401


def test_admin_appointments_require_authentication(client):
    response = client.get("/api/admin/appointments")
    assert response.status_code == 401


def test_accepts_valid_half_hour_slot():
    day, start = parse_booking_time(next_weekday(), "10:00")
    assert day.isoformat() == next_weekday()
    assert start.isoformat(timespec="minutes") == "10:00"


@pytest.mark.parametrize("start_time", ["09:07", "12:00", "12:30", "16:45"])
def test_rejects_times_outside_available_slots(start_time):
    with pytest.raises(ValueError):
        parse_booking_time(next_weekday(), start_time)


def test_rejects_weekends():
    day = date.today() + timedelta(days=1)
    while day.weekday() < 5:
        day += timedelta(days=1)
    with pytest.raises(ValueError, match="Monday through Friday"):
        parse_booking_time(day.isoformat(), "10:00")


def test_rejects_past_dates():
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    with pytest.raises(ValueError, match="past"):
        parse_booking_time(yesterday, "10:00")
