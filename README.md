# Lead-OS
Automate sales, sale calls, emails and leads

## Run locally

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
copy .env.example .env    # then fill in values
.venv\Scripts\uvicorn app.main:app --reload
```

Run tests with `.venv\Scripts\python -m pytest`.

## Settings

| Setting | What it does |
|---|---|
| `ANTHROPIC_API_KEY` | Turns on the Claude agent brain. Without it, scripted replies are used. |
| `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` | Sends customer messages by Gmail (app password, not your normal password). |
| `DATABASE_URL` | Postgres connection string. Without it, a local SQLite file in `data/` is used. |
| `ADMIN_API_KEY` | Required to view or change business (tenant) settings. |
| `MESSAGING_WEBHOOK_URL`, `CRM_WEBHOOK_URL` | Optional webhooks for SMS and CRM sync. |

## Businesses (tenants)

Each lead belongs to a business via `tenant_id`. A demo business, `demo-hvac`, is created on startup.
Add or update one with the admin key:

```
curl -X PUT https://YOUR-APP.onrender.com/api/tenants/acme-plumbing \
  -H "X-Admin-Key: YOUR_ADMIN_API_KEY" -H "Content-Type: application/json" \
  -d '{"tenant_id": "acme-plumbing", "business_name": "Acme Plumbing", "service_postal_codes": ["10001", "10002"], "booking_url": "https://acme.example/book"}'
```

## Pilot access and messaging

All `/api/leads` and `/api/demo` operations require the `X-Admin-Key` header. Use only from a trusted server-side integration; never embed the key in public forms or client-side code. This is a single trusted operator pilot, not tenant-isolated authentication. Do not share the operator key with customers. Do not onboard multiple independent operators until per-tenant authorization is implemented.

New and updated leads invoke the active agent when appropriate. A simulated or failed message is not proof of delivery. Configure and test a messaging provider before accepting real inquiries. Inbound reply webhooks, persistent retry/deduplication and a follow-up job runner are not yet verified or implemented end-to-end. No real customer data should be used for demos until the deployment and access controls are tested.
