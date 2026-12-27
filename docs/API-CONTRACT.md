# Shared API contract – Stationery Shop 73586 ⇄ Bookshop 72865

Both applications expose **the same endpoint with the same JSON format**, so each backend can
read the other one's products.

## `GET /api/products`

Returns a JSON **array** of the application's **own (local) products only**.
It must never include products fetched from the partner – otherwise the two
applications would call each other in a loop.

```http
GET https://<app-url>/api/products
Accept: application/json
```

```json
[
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
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | number | yes | the product's id in the owner's database |
| `name` | string | yes | shown as the product title |
| `description` | string | no | short text, may be empty |
| `price` | number | yes | two decimals, e.g. `19.99` |
| `currency` | string | yes | `"PLN"` |
| `stock` | number | yes | `0` = out of stock |
| `category` | string | no | e.g. `"Books"`, `"Electronics"` |
| `supplier` | string | yes | the owning shop's display name, e.g. `"Bookshop 72865"` / `"Stationery shop 73586"` |

Rules:

- Status `200` and `Content-Type: application/json`.
- Extra fields are allowed and ignored by the other side.
- Optional: `GET /api/products/{id}` returns one object (or `404`).
- The endpoint must be public (no login).

## Each application also

- keeps CRUD for its own products in its **own database** (never shared);
- calls the partner's `GET /api/products` **from its backend**, with a timeout;
- shows two sections in its web page: **Our products** and **External supplier products**;
- keeps working when the partner is down (shows a message instead of crashing).
