# Commands

Run these from the repository's top folder.

## Development

```bash
make setup-dev       # create app/.env.dev with random secrets (does nothing if it exists)
make dev             # build and start, and show the logs until you press Ctrl+C
make dev-up          # start in the background
make dev-down        # stop, and keep the data
make dev-logs        # follow the logs
make check-dev       # what's running, and whether the API is ready
make dev-seed        # add the sample school, or whatever part of it is missing
make dev-db-clear    # empty the database (asks first)
```

| | Address |
| --- | --- |
| Website | <http://localhost:4200> |
| API documentation | <http://localhost:8000/docs> |
| Scan reader | <http://localhost:3000> |

### Emails

In development, emails are written to the log instead of being sent. To get a set-up, password or invitation link, run:

```bash
make logs-email-dev
```

To send them for real, set `EMAIL_CONSOLE_MODE=false` in `app/.env.dev` and add your own [Resend](https://resend.com) key.

### An admin account

```bash
make create-admin EMAIL=you@example.com FIRST_NAME=Your LAST_NAME=Name
```

It asks for a password, or takes one from `PASSWORD=`.

### Old student records

Archived courses keep their scans and grades for a set number of months. This deletes whatever is past its date, and asks first:

```bash
make dev-archive
```

## Tests

```bash
make test-backend    # or test-admin, test-auth, test-courses, test-database, test-storage
make test-frontend
make test-omr
```

For a coverage report of the API:

```bash
cd app
docker compose --env-file .env.dev -f docker-compose.yml -f docker-compose.dev.yml \
  run --rm backend pytest tests --cov=. --cov-report=term-missing
```

For the website, from `app/frontend`:

```bash
npm ci
npm test -- --watch=false --coverage
```

## On a server

```bash
make setup-prod          # create app/.env.prod with random secrets
```

Then open `app/.env.prod`, change the `example.com` addresses to your own, and add a Resend key.

```bash
make prod                # build, update the database and start
make check-prod          # what's running, and whether it's ready
make prod-logs           # follow the logs
make logs-migrate-prod   # look here if the database update failed
make prod-down           # stop, and keep the data
```

To make yourself an admin:

```bash
make create-admin-prod EMAIL=you@example.com FIRST_NAME=Your LAST_NAME=Name
```

Only the website's port is open, and it's plain HTTP. Put something in front of it that handles HTTPS, like Caddy or your host's load balancer.

The data lives in four Docker volumes: `aperture_postgres_data`, `aperture_garage_meta`, `aperture_garage_data` and `aperture_omr_data`. Back all of them up. Development has its own, which start with `aperture-dev`, so the two can run on one computer without mixing.
