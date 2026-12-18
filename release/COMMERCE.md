# KARMA 1.7.0

Apply migration_170.sql once to an existing karma schema before deployment. For fresh installations schema.sql already contains these tables. Run the existing provisioning script for a new instance. The runtime has a single writer. Settings are loaded at startup and changed through the owner API.

## Operation

Checkout defaults to off. Simulations deliver real virtual items to the owner only. They are labeled separately from sales. The sales figure sums delivered live orders in EUR before fees. It excludes orders under review. Reward counts include ad-free Premium claims and are separate from ad revenue. Dates use UTC. Pending orders are never proof of payment.

The private panel offers 1, 7 and 30 calendar days, at most 30 recent orders and 40 owner actions. The rewards switch pauses new claims for the configured source including Premium. It cannot turn on a Google campaign. Existing per-kind limits still apply. The test reward amount is fixed at the start of the attempt.

## Paysera Checkout Modern

Use a dedicated merchant project in test mode. On the server only, set PAYSERA_CLIENT_ID and PAYSERA_CLIENT_SECRET, KARMA_PUBLIC_URL to the canonical HTTPS origin, and KARMA_CHECKOUT to test. The payment link is restricted to the owner in test mode. No live keys or payment data belong in the repository. The server requires matching project mode and a signed order amount_paid_updated webhook at /api/paysera. Raw body HMAC, remote ID, merchant reference, order currency, price and paid amount must match. A browser redirect cannot award goods.

Before considering live mode, verify the hosted redirect, cancellation, delivery and retry against a merchant test project, review pricing, terms, privacy, refund handling and operator approval. Do not mix test and live projects. Check outstanding orders before changing credentials. KARMA_CHECKOUT=live requires a project enabled for collection. Set it back to off to stop new checkouts. Preserve credentials to validate callbacks for outstanding orders.

Review flagged orders against the provider account. A refund event flags the order and excludes it from sales for manual reconciliation. It never automatically removes previously granted goods. No automatic chargebacks, tax reports, subscriptions or Google ad revenue imports are included.

## Regression checks

Run sh release/build-cloud.sh on a clean checkout. After assembly, run PYTHONPATH=. python release/test_170.py for isolated HTTP and simulated provider checks. With Playwright and Chromium installed run PYTHONPATH=. python release/browser_170.py and python release/cloud_checks.py.

[Paysera first payment](https://developers.paysera.com/guides/checkout-modern/getting-started/your-first-payment) · [Project mode](https://developers.paysera.com/api/checkout-modern/get-project) · [Webhook contract](https://developers.paysera.com/guides/checkout-modern/api-integration/webhooks)
