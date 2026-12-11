# Stationery Shop 73586 – Cross-Application REST API Integration

Team Project – IT · Vistula University · Practical assignment *Cross-Application REST API Integration*

| | |
|---|---|
| **Student** | Bhavika – **73586** – GitHub `vistula-team-project-73586` |
| **Partner** | Maist – **72865** – GitHub `vistula-team-project-72865` |
| **This application (live)** | https://cross-app-stationery-73586.onrender.com |
| **Partner application (live)** | https://cross-app-bookshop-72865.onrender.com |
| **Partner GitHub repository** | https://github.com/vistula-team-project-72865/cross-app-bookshop-72865 |

> Both apps run on Render's free plan. After some time without visitors the first request can take
> up to ~50 s while the server wakes up. If the partner section shows "unavailable" the first time,
> click **Reload partner products** after a moment.

## Description

**Stationery Shop 73586** is a small online stationery shop (notebooks, pens, markers…) that also
shows the books of an **external supplier** – my partner's **Bookshop 72865** – like a marketplace
with its own products and third-party products.

- **Our products** – full CRUD (add, edit, delete, list) stored in **our own PostgreSQL database** (Supabase).
- **External supplier products** – fetched **by our backend** from the partner's REST API
  (`GET https://cross-app-bookshop-72865.onrender.com/api/products`) and shown in a separate,
  clearly labelled section (yellow, read-only).
- Our own products are published for the partner at **`GET /api/products`** in the shared JSON
  format ([docs/API-CONTRACT.md](docs/API-CONTRACT.md)).
- **Partner down?** The call has a **5 s connect / 15 s read timeout**. If it fails, the page shows a
  message (e.g. *"Partner API is temporarily unavailable"*) and our own products keep working.
  If we got the partner's products earlier, the last known list is shown in grey, marked as old.

## Architecture

```mermaid
flowchart LR
    subgraph A["Stationery Shop 73586 (this repo) – Render"]
        UA["Web page<br/>Our products + External supplier products"] -->|"/api/products (CRUD)<br/>/api/external-products"| BA["Python Flask backend"]
        BA -->|SQLAlchemy| DA[("PostgreSQL<br/>Supabase – table product")]
    end
    subgraph B["Bookshop 72865 (partner repo) – Render"]
        UB["Web page<br/>Our books + External supplier products"] --> BB["Java Spring Boot backend"]
        BB -->|JPA| DB[("PostgreSQL<br/>Supabase – schema bookshop")]
    end
    BA -- "GET /api/products (REST, JSON)" --> BB
    BB -- "GET /api/products (REST, JSON)" --> BA
```

- Each application has **its own database**; neither touches the other's database.
- The two backends talk **only through REST** (backend → backend, the browser never calls the partner).
- `/api/products` returns **only our own products**, so the two apps never call each other in a loop.

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Flask 3, Flask-SQLAlchemy |
| Partner client | `requests` with `timeout=(5, 15)` (connect 5 s, read 15 s) |
| Database | PostgreSQL on Supabase (production) · SQLite file (local default) |
| Front-end | HTML template + CSS + vanilla JavaScript |
| Tests | pytest (CRUD, contract format, validation, partner down, timeout) |
| Hosting | Render (free web service, `gunicorn`) |

### Files

```
app.py              Flask app: web page, CRUD + /api/products, /api/external-products
models.py           Product table + demo products added on first start
partner_client.py   calls the partner's API (timeout, error handling, last known list)
templates/index.html  the web page (two sections)
static/app.js       loads both sections, add / edit / delete form
static/style.css    styles
tests/test_app.py   automatic tests
render.yaml         Render deployment settings
docs/API-CONTRACT.md  shared JSON format agreed with the partner
```

## REST API

Base URL: `https://cross-app-stationery-73586.onrender.com` (or `http://localhost:5000` locally).

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/products` | **Public API for the partner** – our products in the shared format |
| `GET` | `/api/products/{id}` | one product (`404` if it does not exist) |
| `POST` | `/api/products` | create a product → `201 Created` |
| `PUT` | `/api/products/{id}` | update a product |
| `DELETE` | `/api/products/{id}` | delete a product → `204 No Content` |
| `GET` | `/api/external-products` | partner's products, fetched by our backend (+ status) |
| `GET` | `/api/info` | app name, student IDs, partner URL |
| `GET` | `/health` | health check (used by Render) |

### `GET /api/products` – what the partner reads

```bash
curl https://cross-app-stationery-73586.onrender.com/api/products
```

```json
[
  {
    "id": 1,
    "name": "A5 Dotted Notebook",
    "description": "120 pages, 100 g/m² paper, hard cover.",
    "price": 24.99,
    "currency": "PLN",
    "stock": 15,
    "category": "Notebooks",
    "supplier": "Stationery Shop 73586"
  },
  {
    "id": 2,
    "name": "Gel Pen Set (10 colours)",
    "description": "0.5 mm gel pens in 10 colours.",
    "price": 18.5,
    "currency": "PLN",
    "stock": 30,
    "category": "Pens",
    "supplier": "Stationery Shop 73586"
  }
]
```

### `GET /api/products/{id}`

```bash
curl https://cross-app-stationery-73586.onrender.com/api/products/999
```

```json
{ "error": "Product not found" }
```
(status `404`)

### `POST /api/products`

```bash
curl -X POST https://cross-app-stationery-73586.onrender.com/api/products \
  -H "Content-Type: application/json" \
  -d '{"name":"Sticky Notes","description":"Yellow, 76x76 mm, 100 sheets","price":7.49,"stock":40,"category":"Paper"}'
```

```json
{
  "id": 6,
  "name": "Sticky Notes",
  "description": "Yellow, 76x76 mm, 100 sheets",
  "price": 7.49,
  "currency": "PLN",
  "stock": 40,
  "category": "Paper",
  "supplier": "Stationery Shop 73586"
}
```
(status `201`). Wrong data gives `400`, e.g. `{"error": "Name is required."}`.

### `PUT /api/products/{id}`

```bash
curl -X PUT https://cross-app-stationery-73586.onrender.com/api/products/6 \
  -H "Content-Type: application/json" \
  -d '{"name":"Sticky Notes","description":"Yellow, 76x76 mm, 100 sheets","price":6.99,"stock":35,"category":"Paper"}'
```

Returns the updated product (`200`), or `404` if it does not exist.

### `DELETE /api/products/{id}`

```bash
curl -X DELETE https://cross-app-stationery-73586.onrender.com/api/products/6
```

Returns `204 No Content` (or `404`).

### `GET /api/external-products` – partner's products, fetched by our backend

Partner reachable:

```json
{
  "available": true,
  "stale": false,
  "partner": "Bookshop 72865",
  "source": "https://cross-app-bookshop-72865.onrender.com/api/products",
  "fetchedAt": "2026-12-11T12:05:03+01:00",
  "message": null,
  "products": [
    {
      "id": 2,
      "name": "Solaris",
      "description": "by Stanisław Lem – Classic science-fiction novel about a mysterious ocean planet.",
      "price": 39.99,
      "currency": "PLN",
      "stock": 7,
      "category": "Books",
      "supplier": "Bookshop 72865"
    }
  ]
}
```

Partner down or too slow (our shop keeps working):

```json
{
  "available": false,
  "stale": false,
  "partner": "Bookshop 72865",
  "source": "https://cross-app-bookshop-72865.onrender.com/api/products",
  "fetchedAt": null,
  "message": "Partner API did not answer within 15 s.",
  "products": []
}
```

## Run locally

Needs Python 3.10+.

```bash
git clone https://github.com/vistula-team-project-73586/cross-app-stationery-73586.git
cd cross-app-stationery-73586
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000. Without `DATABASE_URL` the app uses a local SQLite file (`instance/shop.db`)
with 5 demo products, and it calls the live partner app by default.

Optional environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `sqlite:///shop.db` | database connection string (Supabase Postgres in production) |
| `PARTNER_API_URL` | `https://cross-app-bookshop-72865.onrender.com` | partner app base URL |
| `PARTNER_NAME` | `Bookshop 72865` | partner name shown on the page |
| `SHOP_NAME` | `Stationery Shop 73586` | our name, also sent as `supplier` |
| `PARTNER_TIMEOUT` | `15` | read timeout (seconds) for the partner call |

Run the tests:

```bash
python -m pytest -v
```

## Deployment (Render + Supabase)

1. **Supabase**: create a project → *Connect* → copy the **Session pooler** connection string
   (`postgresql://postgres.<id>:<password>@aws-…pooler.supabase.com:5432/postgres`). The table is created
   automatically on first start.
2. **Render**: *New → Web Service* → connect this repo. Settings (also in `render.yaml`):
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --workers 1 --threads 4 --timeout 60`
   - Environment: `DATABASE_URL` = the Supabase string, `PARTNER_API_URL` =
     `https://cross-app-bookshop-72865.onrender.com`, `PYTHON_VERSION` = `3.12.8`
3. Check `https://<app>.onrender.com/api/products` and the main page.

## Screenshots

Both sections – our products (our database) and external supplier products (partner API):

![Both sections](docs/screenshots/both-sections.png)

Partner API unavailable – a message is shown and our own products still work:

![Partner unavailable](docs/screenshots/partner-unavailable.png)
