// Public bounded curated evidence reader. No caller-defined SQL, network URL,
// trace submission, write operation, secret disclosure or external action.
const CASES = new Set([
  'gcp-2025-06-12', 'gcp-2026-08-20', 'masked-chain',
  'missing-span', 'unstable-repeat', 'healthy-complete', 'budget-review', 'order-sensitive',
]);
const ORIGIN = 'https://manazafzal.com.au';
const HEADERS = {
  'Content-Type': 'application/json; charset=utf-8',
  'X-Content-Type-Options': 'nosniff',
  'Access-Control-Allow-Origin': ORIGIN,
  'Access-Control-Allow-Methods': 'GET, OPTIONS',
  'Vary': 'Origin',
};
function reply(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status, headers: { ...HEADERS, 'Cache-Control': status === 200 ? 'public, max-age=60' : 'no-store' },
  });
}
Deno.serve(async (req: Request) => {
  const origin = req.headers.get('Origin');
  if (origin && origin !== ORIGIN) return reply({ error: 'Origin not allowed' }, 403);
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: HEADERS });
  if (req.method !== 'GET') return reply({ error: 'Read-only curated evidence' }, 405);
  const url = new URL(req.url);
  const entries = Array.from(url.searchParams.entries());
  const selected = url.searchParams.get('case') ?? 'masked-chain';
  if (entries.length > 1 || (entries.length === 1 && entries[0][0] !== 'case') || !CASES.has(selected))
    return reply({ error: 'Select a curated case' }, 400);
  try {
    const host = new URL(Deno.env.get('SUPABASE_URL') || '');
    const key = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
    if (!key || host.protocol !== 'https:' || !host.hostname.endsWith('.supabase.co')) throw Error('Configuration unavailable');
    // Fixed server-side service key; never returned. Database RPC grants only
    // server role, with hardcoded public-study tenant and curated case predicate.
    const result = await fetch(new URL('/rest/v1/rpc/portfolio_v3_atlas_demo', host), {
      method: 'POST', headers: {
        'apikey': key, 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json',
      },
      body: JSON.stringify({ p_case: selected }), signal: AbortSignal.timeout(5000),
    });
    if (!result.ok) throw Error('Database unavailable');
    const raw = await result.text();
    if (raw.length > 300000) throw Error('Evidence exceeds response budget');
    const payload = JSON.parse(raw);
    if (payload?.schema_version !== 'portfolio-v3-atlas/1' || payload?.health?.database_read !== true ||
        payload?.incident?.case !== selected) throw Error('Unexpected database response');
    return reply(payload, payload.health.all_replay_checks_pass === true ? 200 : 503);
  } catch {
    return reply({ error: 'Evidence database unavailable or validation failed', health: { database_read: false } }, 503);
  }
});
