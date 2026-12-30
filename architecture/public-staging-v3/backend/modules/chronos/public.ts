/** Public read-only curated evidence. All DB authorization is server-side. */
const origins = new Set(['https://manazafzal.com.au', 'https://www.manazafzal.com.au']);
function reply(body: unknown, status: number, origin: string | null) {
  const headers: Record<string,string> = {
    'content-type':'application/json; charset=utf-8',
    'cache-control':'no-store',
    'x-content-type-options':'nosniff',
    'vary':'Origin',
  };
  if (origin && origins.has(origin)) headers['access-control-allow-origin']=origin;
  return new Response(JSON.stringify(body), {status,headers});
}
export const chronos = async (req:Request) => {
  const origin=req.headers.get('origin');
  if (origin && !origins.has(origin)) return reply({error:'ORIGIN_NOT_ALLOWED'},403,null);
  if (req.method==='OPTIONS') {
    const headers:Record<string,string>={'access-control-allow-methods':'GET, OPTIONS','access-control-allow-headers':'accept, content-type','access-control-max-age':'600','vary':'Origin'};
    if (origin) headers['access-control-allow-origin']=origin;
    return new Response(null,{status:204,headers});
  }
  if (req.method!=='GET') return reply({error:'READ_ONLY'},405,origin);
  const url=new URL(req.url);
  if ([...url.searchParams.keys()].some(k=>k!=='view') || url.searchParams.getAll('view').length>1) return reply({error:'INVALID_QUERY'},400,origin);
  const view=url.searchParams.get('view') ?? 'baseline';
  if (view!=='baseline' && view!=='corrected') return reply({error:'CURATED_VIEWS_ONLY'},400,origin);
  const backend=Deno.env.get('SUPABASE_URL');
  const credential=Deno.env.get('SUPABASE_ANON_KEY');
  if (!backend || !credential) return reply({error:'SERVICE_UNAVAILABLE'},503,origin);
  try {
    const response=await fetch(`${backend}/rest/v1/rpc/portfolio_v3_chronos_demo`,{
      method:'POST',
      headers:{apikey:credential,authorization:`Bearer ${credential}`,'content-type':'application/json'},
      body:JSON.stringify({p_view:view}),signal:AbortSignal.timeout(5000),
    });
    if(!response.ok) return reply({error:'EVIDENCE_UNAVAILABLE'},503,origin);
    const text=await response.text();
    if(text.length>120_000) return reply({error:'EVIDENCE_UNAVAILABLE'},503,origin);
    const parsed:unknown=JSON.parse(text);
    if(!parsed || typeof parsed!=='object' || !('study' in parsed) || !('summary' in parsed)) return reply({error:'EVIDENCE_UNAVAILABLE'},503,origin);
    return reply(parsed,200,origin);
  } catch {
    return reply({error:'EVIDENCE_UNAVAILABLE'},503,origin);
  }
};
