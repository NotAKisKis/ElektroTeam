# Frontend integration backlog — Oleksii

Deliver the backlog once the backend is ready, together with the actual API
docs /docs on FastAPI, docs/auth-api.md, docs/orders-api.md,
docs/admin-orders-api.md, and the final statistics/Compose instructions.
These tasks are not marked done until Oleksii implements and verifies them.

| Task | Frontend work / acceptance |
|---|---|
| T00 | Catalogue and admin layout; cart UI with add/remove/change quantity and empty state. |
| T01 | GET /api/categories and /api/products, product card/detail; search/filter/sort visible catalogue data; empty and unavailable product states. |
| T02 | Show final_price_grosz on catalogue/card/cart; original price crossed out only when discounted; zero final price is valid. |
| T03 | Product create/edit forms; discount_type none/percent/fixed, discount_value (percent or grosz); validate errors and stock. |
| T04 | Login/me/logout; keep CSRF token in memory, credentials include, reload me, show invalid password/session expired. See auth-api.md. |
| T05 | Staff-only actions with X-CSRF-Token; archive confirmation, archived list, restore; hide archived products publicly, show zero stock as unavailable. |
| T06 | Guest cart in browser; retain IDs and quantities, call POST /api/cart/quote, use server totals, handle stock conflicts. |
| T07 | Contact/address form and POST /api/orders with expected_total_grosz and a random request_id; show receipt after 201/200; only then clear cart. |
| T08 | Preserve cart/form on error; retry network failure with same request_id/payload; new key after confirmed changes; refresh quote on 409; show 422 errors; prevent double clicks. |
| T09 | Admin orders list, statuses/filter, empty/loading/error/session states; GET /api/admin/orders. |
| T10 | Order detail including contact, address, price/name snapshots, quantities and totals; GET /api/admin/orders/{id}. |
| T11 | PATCH /api/admin/orders/{id}; allowed_statuses drives action buttons; confirm cancellation, refresh order/list/stock, handle 409. |
| T12 | Run Compose with Vitalii using statistics-api.md. Verify normal checkout with worker stopped, queue growth and recovery; show loading/empty/error states. |
| T13 | Connect GET /api/admin/statistics (staff cookie, credentials include) for completed_count and revenue_grosz/100 PLN; display 200 zero separately from 503, handle 401/403, refresh manually and after completion. Eventual update, not instant. |
| T14 | Pending: complete demo from clean copy, integration tests, bug fixes, PR references and screenshots. |
| T15 | Pending: verify final launch instructions, authorship, contribution description, release and AI disclosure with Vitalii. |

Current backend is a local university prototype with a staff flag, not group
RBAC; public registration and server-side cart merging are not implemented.
No online payments. Only fictitious customer data for demos.
