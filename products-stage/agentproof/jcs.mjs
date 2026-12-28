// Bounded I-JSON parser plus RFC 8785 canonical serialization. No normalization.
export const LIMITS = Object.freeze({ bytes: 65536, depth: 32, nodes: 8192 });
const enc = new TextEncoder(),
  dec = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
function fail(reason) {
  throw new Error(reason);
}
export function scalar(s) {
  if (typeof s !== "string") fail("INVALID_STRING");
  for (let i = 0; i < s.length; i++) {
    let v = s.charCodeAt(i);
    if (v >= 0xd800 && v <= 0xdbff) {
      let w = s.charCodeAt(++i);
      if (!(w >= 0xdc00 && w <= 0xdfff)) fail("INVALID_UNICODE");
      v = 0x10000 + ((v - 0xd800) << 10) + (w - 0xdc00);
    } else if (v >= 0xdc00 && v <= 0xdfff) fail("INVALID_UNICODE");
    if ((v >= 0xfdd0 && v <= 0xfdef) || (v & 0xffff) === 0xfffe || (v & 0xffff) === 0xffff)
      fail("INVALID_UNICODE");
  }
  return s;
}
export function strictParse(input, { exactIntegers = false } = {}) {
  if (typeof input === "string") {
    scalar(input);
    if (input.length > LIMITS.bytes) fail("INPUT_LIMIT");
    input = enc.encode(input);
  }
  if (!(input instanceof Uint8Array) || input.byteLength > LIMITS.bytes) fail("INPUT_LIMIT");
  const s = dec.decode(input);
  let i = 0,
    count = 0;
  const ws = () => {
    while (i < s.length && /[ \t\r\n]/.test(s[i])) i++;
  };
  function string() {
    if (s[i++] !== '"') fail("INVALID_JSON");
    const start = i - 1;
    while (i < s.length) {
      let c = s[i++];
      if (c === '"') return scalar(JSON.parse(s.slice(start, i)));
      if (c === "\\") {
        if (i >= s.length) fail("INVALID_JSON");
        i++;
      } else if (c.charCodeAt(0) < 32) fail("INVALID_JSON");
    }
    fail("INVALID_JSON");
  }
  function value(d) {
    if (d > LIMITS.depth || ++count > LIMITS.nodes) fail("INPUT_LIMIT");
    ws();
    let c = s[i];
    if (c === '"') return string();
    if (c === "{") {
      i++;
      ws();
      const o = Object.create(null),
        seen = new Set();
      if (s[i] === "}") {
        i++;
        return o;
      }
      for (;;) {
        ws();
        let k = string();
        if (seen.has(k)) fail("DUPLICATE_KEY");
        seen.add(k);
        ws();
        if (s[i++] !== ":") fail("INVALID_JSON");
        o[k] = value(d + 1);
        ws();
        let ch = s[i++];
        if (ch === "}") return o;
        if (ch !== ",") fail("INVALID_JSON");
      }
    }
    if (c === "[") {
      i++;
      ws();
      let a = [];
      if (s[i] === "]") {
        i++;
        return a;
      }
      for (;;) {
        a.push(value(d + 1));
        ws();
        let ch = s[i++];
        if (ch === "]") return a;
        if (ch !== ",") fail("INVALID_JSON");
      }
    }
    for (const [lit, val] of [
      ["true", true],
      ["false", false],
      ["null", null],
    ])
      if (s.startsWith(lit, i)) {
        i += lit.length;
        return val;
      }
    const m = /^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/.exec(s.slice(i));
    if (!m) fail("INVALID_JSON");
    i += m[0].length;
    const token = m[0];
    // Before binary64 conversion, enforce the authorization profile if requested.
    // Bound significant integer digits first (no BigInt or unbounded conversion).
    if (exactIntegers && !/^(?:0|-?[1-9][0-9]{0,15})$/.test(token)) fail("EXACT_INTEGER_REQUIRED");
    const n = Number(token);
    if (!Number.isFinite(n)) fail("NONFINITE");
    if (exactIntegers && (!Number.isSafeInteger(n) || String(n) !== token)) fail("EXACT_INTEGER_REQUIRED");
    return n;
  }
  const v = value(0);
  ws();
  if (i !== s.length) fail("INVALID_JSON");
  return v;
}
export function canonical(value) {
  let count = 0,
    units = 0;
  const ancestors = new Set();
  const limitedString = (s) => {
    if ((units += s.length) > LIMITS.bytes) fail("INPUT_LIMIT");
    return JSON.stringify(scalar(s));
  };
  function serialize(v, d) {
    if (d > LIMITS.depth || ++count > LIMITS.nodes) fail("INPUT_LIMIT");
    if (v === null) return "null";
    if (typeof v === "string") return limitedString(v);
    if (typeof v === "boolean") return String(v);
    if (typeof v === "number") {
      if (!Number.isFinite(v)) fail("NONFINITE");
      return JSON.stringify(v);
    }
    if (typeof v !== "object" || ancestors.has(v)) fail("UNSUPPORTED_VALUE");
    ancestors.add(v);
    let result;
    if (Array.isArray(v)) {
      if (
        Object.getPrototypeOf(v) !== Array.prototype ||
        v.length > LIMITS.nodes ||
        Reflect.ownKeys(v).length !== v.length + 1
      )
        fail("UNSUPPORTED_VALUE");
      const parts = [];
      for (let j = 0; j < v.length; j++) {
        let desc = Object.getOwnPropertyDescriptor(v, String(j));
        if (!desc || !("value" in desc)) fail("UNSUPPORTED_VALUE");
        parts.push(serialize(desc.value, d + 1));
      }
      result = "[" + parts.join(",") + "]";
    } else {
      if (![null, Object.prototype].includes(Object.getPrototypeOf(v))) fail("UNSUPPORTED_VALUE");
      let keys = Reflect.ownKeys(v);
      if (keys.some((k) => typeof k !== "string")) fail("UNSUPPORTED_VALUE");
      keys.sort();
      result =
        "{" +
        keys
          .map((k) => {
            let desc = Object.getOwnPropertyDescriptor(v, k);
            if (!desc.enumerable || !("value" in desc)) fail("UNSUPPORTED_VALUE");
            return limitedString(k) + ":" + serialize(desc.value, d + 1);
          })
          .join(",") +
        "}";
    }
    ancestors.delete(v);
    return result;
  }
  const bytes = enc.encode(serialize(value, 0));
  if (bytes.length > LIMITS.bytes) fail("INPUT_LIMIT");
  return bytes;
}
export const canonicalize = (input) => canonical(strictParse(input));

export const strictIntentParse = (input) => strictParse(input, { exactIntegers: true });
