"""Create local presentation accounts and sample bookings.

Run after applying the Supabase migration. This script never embeds a default
admin credential; it asks for the admin email and password interactively.
"""

from datetime import date, timedelta
from getpass import getpass
import os
import secrets

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.environ["SUPABASE_URL"]
service_key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
admin_email = input("Admin email: ").strip().lower()
admin_password = getpass("Admin password (12+ characters): ")
if len(admin_password) < 12:
    raise SystemExit("Use an admin password with at least 12 characters.")

client = create_client(url, service_key)
admin = client.auth.admin.create_user({"email": admin_email, "password": admin_password, "email_confirm": True, "user_metadata": {"full_name": "BeamTech Admin"}}).user
client.table("profiles").update({"role": "admin"}).eq("id", admin.id).execute()

demo_password = os.getenv("EASYBOOK_DEMO_PASSWORD") or secrets.token_urlsafe(16)
demo_users = []
for name, email in (("Jordan Lee", "jordan@example.com"), ("Amara Okafor", "amara@example.com")):
    created = client.auth.admin.create_user({"email": email, "password": demo_password, "email_confirm": True, "user_metadata": {"full_name": name}}).user
    demo_users.append((created.id, name, email))

def next_weekday(offset):
    value = date.today() + timedelta(days=offset)
    while value.weekday() > 4:
        value += timedelta(days=1)
    return value

sample_rows = []
for index, (customer_id, name, email) in enumerate(demo_users):
    day = next_weekday(index + 2)
    start = "10:00" if index == 0 else "14:30"
    sample_rows.append({"booking_reference": f"BK-DEMO-{index + 1:03d}", "customer_id": customer_id, "appointment_date": day.isoformat(), "start_time": start, "end_time": "10:30" if index == 0 else "15:00", "purpose": "Cloud Solutions" if index == 0 else "IT Consultation", "notes": "Sample presentation booking", "status": "confirmed"})
client.table("appointments").upsert(sample_rows, on_conflict="booking_reference").execute()
print("Demo accounts created.")
print(f"Customers: jordan@example.com and amara@example.com / {demo_password}")
print(f"Admin: {admin_email} / (the password you entered)")
