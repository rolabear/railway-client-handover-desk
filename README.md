# Client Handover Desk

A small self-hosted website launch checklist for independent web designers and small agencies. Create projects with ten practical launch tasks, add custom items, track completion and export all your data as JSON. No third-party libraries, no external API calls and no analytics.

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/client-handover-desk)

Deploy using the tested Railway Marketplace template, which configures the storage volume, domain and generated password automatically. If you're new to Railway, [this referral link](https://railway.com?referralCode=0cj2pW) may provide eligible signup credits; Thumb Digital may earn hosting credits from qualifying paid referrals.

## Deploy to Railway

Alternatively, deploy manually:

1. Create a service from this public GitHub repository.
2. Attach a persistent volume mounted at `/data`. Do not skip this step.
3. Set `ADMIN_TOKEN` to a long randomly generated password (32 or more random characters). Set `DATA_DIR=/data`.
4. Generate a public domain in Networking. Railway provisions HTTPS.
5. Visit the HTTPS URL and sign in with username `admin` and your generated token as the password.

The health check at `/health` is unauthenticated and returns only health status. Everything else requires authentication. The app uses Railway's injected PORT automatically. Railway usage and volumes are billed to the deploying account; there is no separate subscription to the application.

## Local development

Python 3.11 or later. No package installation required.

```sh
export ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 app.py
```

Visit http://localhost:8080. For local testing only; use HTTPS when exposing the service to the internet. The local database defaults to ./data.

## Data and limitations

This is a single-owner tool. Use a strong unique token, restrict sharing, and do not store passwords or other credentials in project fields. There is no multi-user access, email sending, automatic website testing or client-facing portal. The checklist tracks manual work. Keep one replica with the attached volume, use volume backups and export JSON regularly. Deleting a project removes its tasks.

Maintained by Thumb Digital, https://thumb.nz. For commercial implementation and support, use the contact form on that site.

Original software; MIT license.
