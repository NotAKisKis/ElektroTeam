# Admin orders (T09–T11)

All routes require a staff session. Use credentials: "include" on the frontend.
PATCH also requires X-CSRF-Token from login/me. Guest: 401. Nonstaff: 403.
Admin responses are no-store. Never expose contact/address data in browser logs.

## List

GET /api/admin/orders

Optional status filter: GET /api/admin/orders?status=new
Returns an array, newest order ID first. No pagination in this prototype.

```json
[
  {
    "id": 152,
    "created_at": "2026-12-24 13:00:00",
    "completed_at": null,
    "status": "new",
    "total_grosz": 16000,
    "allowed_statuses": ["processing", "cancelled"]
  }
]
```

SQLite timestamps are UTC. An empty list is [].

## Detail

GET /api/admin/orders/152

```json
{
  "id": 152,
  "contact_name": "Jan Testowy",
  "contact_email": "jan@example.com",
  "address": "ul. Testowa 1",
  "created_at": "2026-12-24 13:00:00",
  "completed_at": null,
  "status": "new",
  "total_grosz": 16000,
  "allowed_statuses": ["processing", "cancelled"],
  "items": [{
    "product_id": 7,
    "product_name": "Test product",
    "unit_price_grosz": 8000,
    "quantity": 2,
    "subtotal_grosz": 16000
  }]
}
```

Order items show price and name snapshots, not current product data.
Missing order: 404.

## Change status

PATCH /api/admin/orders/152

```json
{"status": "processing"}
```

Returns the updated detail (200). Render only buttons corresponding
to allowed_statuses. Confirm cancellation with the operator.

| Status | Polish UI label | Allowed next statuses |
|---|---|---|
| new | Nowe | processing, cancelled |
| processing | W realizacji | shipped, cancelled |
| shipped | Wysłane | completed |
| completed | Zakończone | none |
| cancelled | Anulowane | none |

Invalid transition (409): {"detail":{"code":"invalid_status_transition",
"current_status":"new","allowed_statuses":["processing","cancelled"]}}.
Unknown status: 422. Other 409 codes: status_changed, stock_restore_failed.
Reload the order after conflicts. Cancellation returns stock exactly once,
even for archived products (without restoring their visibility).
Shipped or completed orders cannot be cancelled in this prototype.
Completion records a UTC completed_at timestamp.
RabbitMQ and statistics are not connected in this batch.
