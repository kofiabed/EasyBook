# EasyBook

EasyBook lets customers book appointments with BeamTech Solutions. The frontend uses React and Vite. Flask validates requests and uses Supabase Auth and PostgreSQL for accounts and bookings.

## Project structure

```text
EasyBook/
|-- frontend/
|   |-- src/components/
|   |-- src/pages/
|   |-- src/layouts/
|   |-- src/services/
|   |-- src/assets/
|   -- package.json
|-- backend/
|   |-- app/routes/
|   |-- app/services/
|   |-- app/utils/
|   |-- tests/
|   |-- supabase/migrations/
|   |-- config.py
|   |-- requirements.txt
|   -- run.py
-- README.md
```

## Supabase setup

1. Create a Supabase project and copy its project URL and publishable key (the legacy anon key also works).
2. In Supabase Auth, turn off email confirmation for the local presentation, or keep it on and verify new customer emails before login.
3. Apply `backend/supabase/migrations/202612290001_initial_schema.sql` in the Supabase SQL editor.
4. Copy `backend/.env.example` to `backend/.env` and fill in the project URL and publishable key. The Flask API uses each signed-in customer's JWT and Supabase row-level security; it does not need a service role key to run.
5. Copy `frontend/.env.example` to `frontend/.env.local` and fill in the project URL and public anon key.
6. Register customer accounts from the app. To enable the admin dashboard for a presentation, register an account and run `update public.profiles set role = 'admin' where email = 'your-admin-email';` in the Supabase SQL editor. The optional `backend/scripts/seed_demo.py` script can create sample accounts and bookings, but it requires a server-only service role key in `backend/.env`.

## Run the app

In one terminal:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

In another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

The API health check is `http://127.0.0.1:5000/api/health`.

## Deploy to Vercel

Import the repository as a **Services** project from the repository root. `vercel.json` routes `/api/*` to Flask and all other paths to the Vite frontend. Add `SUPABASE_URL` and `SUPABASE_ANON_KEY` to the Vercel project environment for the backend, and add `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and `VITE_API_URL=/api` for the frontend. Use the publishable key for both anon-key variables. Do not add a service role key to the frontend.

## Double booking demonstration

The database has a partial unique index on appointment date and start time for confirmed bookings. The booking RPC inserts within PostgreSQL, so two simultaneous requests for the same slot cannot both commit. A cancelled appointment no longer matches the index and releases its time.

For a live presentation, sign in as a customer and reserve an open slot. Sign in as a second customer and select the same date. The availability endpoint reports the booked slot as unavailable. For the simultaneous request test, create two demo customers, set `EASYBOOK_CUSTOMER_A_EMAIL`, `EASYBOOK_CUSTOMER_B_EMAIL`, and `EASYBOOK_DEMO_PASSWORD` in the backend environment, start the API, then run `python -m pytest -q` from `backend`. The integration test races both accounts for one open time and expects one `201` and one `409`.

## Environment variables

Backend values are listed in `backend/.env.example`. Frontend values are listed in `frontend/.env.example`. Never commit `.env` or expose `SUPABASE_SERVICE_ROLE_KEY` in Vite.

