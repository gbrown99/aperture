# Aperture website

The Angular website for Aperture. It normally runs in Docker with the rest of
the app (see the [main README](../../README.md)), but you can also run it on its
own.

You need Node 24, and the backend running on
port 8000.

```bash
npm ci
npm start -- --proxy-config proxy.conf.json
```

The site is at `http://localhost:4200` and reloads when you change a file.

## Tests

```bash
npm test
```

## Production build

```bash
npm run build
```

The finished site goes in `dist/`.
