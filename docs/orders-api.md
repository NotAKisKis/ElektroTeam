# Cart and checkout (T06–T08)

No payment integration. The browser keeps cart IDs and quantities (guest
checkout works without registration). The API calculates prices, validates
availability, saves orders and reserves stock by reducing it.

## Quote

POST /api/cart/quote

```json
{"items": [{"product_id": 7, "quantity": 2}]}
```

200 example:

```json
{
  "items": [
    {
      "product_id": 7,
      "name": "Test product",
      "quantity": 2,
      "unit_price_grosz": 8000,
      "subtotal_grosz": 16000
    }
  ],
  "total_grosz": 16000
}
```

The quote is read-only and does not reserve stock. Repeated product IDs are
merged. The API accepts 1–100 input lines, each quantity is a positive integer;
the combined quantity per product cannot exceed 100000.

## Checkout

POST /api/orders

```json
{
  "contact": {"name": "Jan Testowy", "email": "jan@example.com"},
  "address": "ul. Testowa 1, 00-001 Warszawa",
  "items": [{"product_id": 7, "quantity": 2}],
  "expected_total_grosz": 16000,
  "request_id": "replace-with-a-fresh-uuid"
}
```

201 for a new order; 200 for a retry of the same accepted order:

```json
{"order_id": 152, "status": "new", "total_grosz": 16000}
```

Generate a fresh random UUID (e.g. crypto.randomUUID() in the local browser)
for each new checkout action. Reuse the same request_id and payload on retry
after a network error, including after reload if possible. Do not generate a
new ID on each click or timeout. Once the customer changes the confirmed order,
create a new request_id. Clear cart only after 201/200. Block duplicate clicks
while sending, but the backend also prevents duplicate accepted orders.
Do not place contact data in URLs or localStorage.

409 examples (FastAPI wraps domain error fields in detail):

```json
{"detail":{"code":"price_changed","new_total_grosz":16000}}
```

```json
{"detail":{"code":"insufficient_stock","product_id":7,"available":1,"requested":2}}
```

Additional codes: product_unavailable, request_id_conflict, quantity_limit,
total_too_large. 422 means invalid input. 403 means a disallowed browser origin.

For price/stock errors, re-quote, keep form data and ask for confirmation.
The checkout compares the expected **total**, not individual old prices.
A quote is not a reservation. The order stores unit prices and names
from acceptance; later product edits do not change the stored snapshot.

The server checks exact browser origins on checkout when Origin is supplied.
Guest checkout is deliberately unauthenticated; access is not intended for
public production without appropriate abuse controls (e.g. rate limiting).
No order data is returned by public GET endpoints.

## Storage

orders stores contact and address, request_id (unique), request_hash,
total, status, and creation timestamp. order_items stores one row per
product in each order, with quantity, product name and unit price snapshot.
Both tables and stock changes are committed in one SQLite write transaction.
The archive flag keeps references valid.
