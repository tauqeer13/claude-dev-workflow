# Payments playbook

Applies to: checkout, subscriptions, invoices, refunds, payouts, payment provider webhooks and
anything that moves money. Runs on: `dev-workflow:builder` at `Size` `standard` or above;
live keys and live charges are the user's step.

Checklist:
1. Every money-changing call carries an idempotency key; a retry never charges twice.
2. Webhooks: verify the signature, store the event id and ignore duplicates, accept events out
   of order.
3. Amounts are integers in the currency's minor unit, with the currency stored beside them;
   no floating point.
4. The provider is the source of truth: a reconciliation check compares its records with ours.
5. Develop and test only in the provider's test mode; tests cover declined, disputed and
   refunded cases.
6. Prices and entitlements are checked on the server, never trusted from the client.

Done when: the failure cases pass in test mode, duplicate webhooks are proved harmless, and the
reconciliation check runs.
