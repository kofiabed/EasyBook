# EasyBook frontend

React and Vite customer booking and admin interface. The frontend uses Supabase Auth for registration and login, then calls the Flask API for appointments and admin data. The visual style uses navy and white, simple type, and a small number of icons.

## Configure and run

Copy `.env.example` to `.env.local`, then set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. Keep the Supabase service role key out of this directory.

```powershell
npm.cmd install
npm.cmd run dev
```

The Flask API must be running at `VITE_API_URL`. If it runs at another address, update that value in `.env.local`.

## Presentation

1. Register a customer or sign in with the first sample account created by the backend seed script.
2. Choose an available weekday and time, select the appointment purpose, and confirm. The confirmation includes the database booking reference.
3. Open My Appointments to cancel or reschedule. Cancelling releases the slot.
4. Sign in to the admin account created by `backend/scripts/seed_demo.py`. Show the overview, appointments table, search, filters, and customer history.
5. Have both sample customers attempt the same open date and time. The first booking succeeds. After refreshing availability, the time is unavailable to the second account. The backend integration test races both accounts at once and expects HTTP 201 for one request and HTTP 409 for the other.

The live collision test needs a configured Supabase project, a running Flask API, and the generated customer password. See the root README for database setup.
