# Public evidence backend v3

One bounded read-only Supabase Edge Function with ProofWeave, DataChronos, Decision Register and Incident Atlas modules. Uses the public anon role and whitelisted curated RPCs; no external execution or write operations. The browser client `ui/app.mjs` expects the public anon JWT to be substituted into `__PUBLIC_ANON_KEY__` at deployment (never a service-role key). The earlier proof UI is historical; the current direct signed verification client is in last-review-slot/v3/hosted/ui/proof.mjs. The separate three-plane reference is local and NOT the deployed integration. No claim of production processing or independent human review.

Live links: https://manazafzal.com.au/experiment/ and https://manazafzal.com.au/apps/datachronos/v3/ and https://manazafzal.com.au/decision-register/v3/ and https://manazafzal.com.au/apps/incident-atlas/v3/.
