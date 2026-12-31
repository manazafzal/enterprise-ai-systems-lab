// Validate the selected read-only view before showing results. These checks
// establish response consistency only. The server owns provenance and policy.
function requireThat(condition,reason) {
  if (!condition) throw new Error(reason);
}
function pennies(value) {
  requireThat(typeof value === 'string' && /^-?(0|[1-9][0-9]{0,39})$/.test(value),
    'Amount must use an exact integer string');
  return BigInt(value);
}
function checkTotals(rows, key, summary) {
  requireThat(Array.isArray(rows) && rows.length > 0, 'Missing breakdown');
  const keys = new Set();
  let events = 0n, total = 0n;
  for (const row of rows) {
    requireThat(typeof row?.[key] === 'string' && row[key].trim() && !keys.has(row[key]),
      'Missing or duplicated breakdown key');
    keys.add(row[key]);
    requireThat(Number.isSafeInteger(row.events) && row.events >= 0, 'Invalid row count');
    events += BigInt(row.events);
    total += pennies(row.amount_pence);
  }
  requireThat(events === BigInt(summary.events) && total === pennies(summary.amount_pence),
    'Rebuilt totals do not agree');
}
export function validateEvidence(study, selected, data) {
  if (study === 'chronos') {
    const s = data?.summary;
    requireThat(data?.study === 'DataChronos v3' && ['baseline','corrected'].includes(selected) &&
      data.view === selected && data.version === (selected === 'baseline' ? 0 : 1) &&
      data.currency === 'GBP' && data.minor_unit === 'pence', 'Wrong ledger view or unit');
    requireThat(Number.isSafeInteger(s?.events) && s.events > 0 &&
      Number.isSafeInteger(s.accounts) && s.accounts === s.account_totals?.length,
      'Invalid ledger summary');
    checkTotals(s.daily_totals,'effective_on',s);
    checkTotals(s.account_totals,'account',s);
    const change = pennies(s.amount_pence) - pennies(data.baseline_amount_pence);
    requireThat(selected !== 'baseline' || change === 0n,'Baseline differs from the source');
    return {change:change.toString()};
  }
  if (study === 'atlas') {
    requireThat(data?.schema_version === 'portfolio-v3-atlas/1' &&
      typeof selected === 'string' && selected.length && data.incident?.case === selected &&
      data.health?.database_read === true && data.health?.all_replay_checks_pass === true &&
      Array.isArray(data.audit_outcomes) && data.audit_outcomes.length > 0 &&
      data.audit_outcomes.length === data.health.audit_count, 'Case or replay evidence mismatch');
    return {disposition:data.audit_outcomes.at(-1).status ?? 'REVIEW'};
  }
  if (study === 'register') {
    requireThat(data?.mode === 'CURATED_PERSISTED_POSTGRES_PUBLIC_RESEARCH' &&
      data.status === 'HOLD' && Array.isArray(data.anchors) && data.anchors.length === 6 &&
      Array.isArray(data.cases) && data.cases.length === 11 &&
      data.cases.every(c => typeof c?.id === 'string' && c.id.trim() && c.status === 'HOLD') &&
      new Set(data.cases.map(c => c.id)).size === data.cases.length,
      'Curated public register differs from the expected unconfirmed set');
    return {pending:data.cases.length};
  }
  throw Error('Unknown study');
}

// Changing the selection invalidates outstanding requests and rendered results.
export function requestTracker() {
  let version = 0;
  return {
    begin(value) {
      const request = ++version;
      return current => request === version && value === current;
    },
    invalidate() { version++; },
  };
}
