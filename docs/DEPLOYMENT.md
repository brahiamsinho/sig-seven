# Production deployment (single server, HTTPS on a public IP)

`compose.prod.yml` runs PostGIS, Django under Gunicorn and Caddy (built web viewer plus HTTPS). Only ports 80 and 443 are published; `/admin` is not exposed. The development `docker-compose.yml` is unchanged.

HTTPS uses a Let's Encrypt short-lived certificate for the IP address; Caddy renews it automatically, so ports 80 and 443 must stay reachable. To use another address, set `PUBLIC_HOST` in `.env`.

## Requirements

- The public IP must be an associated Elastic IP; otherwise a stop/start breaks the certificate and the app URL.
- Monument places (`/api/poi/`) are not loaded by these steps.
- Security group: inbound 80 and 443 open; 22 restricted to your IP. Do not open 8000 or 5432.
- `.env` in the repository root with `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` and `DJANGO_SECRET_KEY`.
- Docker: `sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2`

## Local files that are not in Git

Copy `backend/var/gis_uagrm`, `backend/var/recognition_uagrm` and `backend/var/clip-uagrm` from the development machine into `backend/var/` on the server.

## Start and load data

```bash
sudo docker compose -f compose.prod.yml up -d --build
sudo docker compose -f compose.prod.yml exec web python manage.py import_infrastructure
sudo docker compose -f compose.prod.yml exec web python manage.py import_infrastructure --apply
```

Run `--apply` only after reviewing the dry run.

## Test user

Use a strong password, never `admin`. The seeder only runs with debug enabled, so enable it for that single command:

```bash
sudo docker compose -f compose.prod.yml exec -e DJANGO_DEBUG=1 web python manage.py seed_visual_user --username demo
```

## Recognition

Set `UAGRM_VISUAL_ENABLED=1` and `OPENAI_API_KEY` in `.env`, then run `up -d` again. Each analysis sends the photo and reference images to OpenAI and has a cost.

## Android app

```bash
flutter build apk --dart-define=API_URL=https://3.146.213.83
```
