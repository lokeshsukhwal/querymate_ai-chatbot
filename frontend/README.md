# QueryMate -- Embedded Frontend Widget

A lightweight, single-screen React chat widget meant to be embedded inside
the existing host web application (iframe or direct mount into a
container `<div>`). It never implements its own login -- it trusts whatever
runtime configuration the host page supplies via `window.QueryMateEmbedConfig`.

## Local development

```bash
npm install
cp .env.example .env   # point VITE_API_BASE_URL at your local backend
npm run dev
```

Since there's no host app during local dev, query-string params are
supported as a fallback for `window.QueryMateEmbedConfig`, e.g.:

```
http://localhost:5173/?customerId=demo-customer&userId=user-42&aiEngine=openai&aiModel=gpt-4o-mini&apiKey=sk-test
```

## Embedding in the host platform

```html
<div id="querymate-root"></div>
<script>
  window.QueryMateEmbedConfig = {
    customerId: "acme-co",
    userId: "u_123",
    sessionToken: "<trusted token>",
    aiEngine: "openai",
    aiModel: "gpt-4o-mini",
    apiKey: "<runtime api key>",
    allowedTables: ["customers", "invoices"],
    apiBaseUrl: "/api/v1",
  };
</script>
<script type="module" src="/querymate-widget/assets/index.js"></script>
```

## Testing

```bash
npm run test
```

## Build

```bash
npm run build   # outputs static assets to dist/
```
