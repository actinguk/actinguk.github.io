# Acting UK editorial approvals

The public mailto option still runs independently. Only the full online article path creates a decision card. Never import mail, attachments, contact fields or pending decisions into the public repository. Each approval can release one submitted article. The editor checks the text, link, rights and dates before approving. Standard date formatting and house artwork apply. The external submission is additional to the normal daily desks.

## Provisioning

1. Use a separate private D1 database named actinguk-desk. Apply schema.sql. Replace the placeholder ID in a local deployment configuration. Route the Worker only to desk.actinguk.com. Do not alter the analytics database or existing MX records.
2. Configure the sending domain and verify actinguk@outlook.com as the fixed Cloudflare Email destination. Verify the sender, delivery and preservation of the Adaptive Card script. Do not enable paid sending.
3. Protect /review/* with Cloudflare Access restricted to the editor. Set ACCESS_ISSUER to the HTTPS team origin without trailing slash and ACCESS_AUD to the application audience. The Worker checks both the signed assertion and the exact email. Keep /action and /submit outside the Access redirect.
4. Store DISPATCH_TOKEN in Worker secrets only. Use actinguk with Actions write for just actinguk/actinguk.github.io. No repository contents token belongs in the Worker. The workflow accepts only the owner on main. Set an expiry and rotate ahead of time.
5. Register the sender, action endpoint and Entra application through the [Microsoft dashboard](https://learn.microsoft.com/en-us/outlook/actionable-messages/email-dev-dashboard). Use a v2 access token, delegated Review.Decide scope, the authorised Microsoft Actions client and the editor identity. Set PROVIDER_ID, TENANT_ID, APP_ID and EDITOR_OID together after approval. Confirm the actual signed identity and scope for this mailbox. Personal Outlook.com eligibility must be tested. If direct actions are unavailable leave PROVIDER_ID unset and use Access confirmation links. Do not use email-only token matching.
6. Run node --test desk/test.mjs on Node 24. Verify staging against an isolated database and simulated dispatch. Check mail delivery, all three decisions, the Access fallback and duplicate prevention. Never dispatch a fictional article to production. After verification set ENABLED to yes in the deployed Worker and add data-intake="enabled" to the pitch form in share-your-news/index.html. Check the public page in Outlook for iOS and desktop. Disable either switch to stop new web intake. Existing reviews continue separately.

## Operations

The links in ordinary HTML mail open a protected confirmation page. GET has no decision effect. Later sends one reminder after 24 hours. The five-minute queue checks embargoes and the public URL. Failed or unconfirmed releases raise an email after an hour. Check the workflow and publication history before retrying an ambiguous dispatch. Rejected and live records expire in seven days and the review database has a 90-day upper limit. Mailbox retention is separate.
