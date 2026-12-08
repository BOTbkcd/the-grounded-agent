const PAGE_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._/-]{0,159}$/;
const VISITOR_ID_PATTERN =
  /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;

function commaSeparated(value) {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

function jsonResponse(origin, payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      'Access-Control-Allow-Origin': origin,
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Access-Control-Max-Age': '86400',
      'Cache-Control': 'no-store',
      'Content-Type': 'application/json; charset=utf-8',
      Vary: 'Origin',
    },
  });
}

function validPageId(pageId) {
  return typeof pageId === 'string' && PAGE_ID_PATTERN.test(pageId);
}

async function helpfulCount(database, pageId) {
  const row = await database
    .prepare(
      "SELECT MAX(0, (SELECT COUNT(*) FROM page_feedback WHERE page_id = ? AND choice = 'helpful') + COALESCE((SELECT helpful_offset FROM page_settings WHERE page_id = ?), 0)) AS helpful",
    )
    .bind(pageId, pageId)
    .first();
  return Number(row?.helpful ?? 0);
}

async function hashVisitor(pageId, visitorId, secret) {
  const key = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode(secret),
    {name: 'HMAC', hash: 'SHA-256'},
    false,
    ['sign'],
  );
  const digest = await crypto.subtle.sign(
    'HMAC',
    key,
    new TextEncoder().encode(
      pageId + String.fromCharCode(0) + visitorId,
    ),
  );
  return Array.from(new Uint8Array(digest), (byte) =>
    byte.toString(16).padStart(2, '0'),
  ).join('');
}

async function verifyTurnstile(token, env) {
  const form = new FormData();
  form.set('secret', env.TURNSTILE_SECRET_KEY);
  form.set('response', token);

  const response = await fetch(
    'https://challenges.cloudflare.com/turnstile/v0/siteverify',
    {method: 'POST', body: form},
  );
  if (!response.ok) {
    return false;
  }
  const result = await response.json();
  return (
    result.success === true &&
    result.action === 'page_feedback' &&
    commaSeparated(env.ALLOWED_TURNSTILE_HOSTNAMES).includes(result.hostname)
  );
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin');
    if (!origin || !commaSeparated(env.ALLOWED_SITE_ORIGINS).includes(origin)) {
      return new Response('Forbidden', {status: 403});
    }
    if (request.method === 'OPTIONS') {
      return new Response(null, {
        status: 204,
        headers: {
          'Access-Control-Allow-Origin': origin,
          'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
          'Access-Control-Allow-Headers': 'Content-Type',
          'Access-Control-Max-Age': '86400',
          Vary: 'Origin',
        },
      });
    }

    const url = new URL(request.url);
    if (url.pathname !== '/votes') {
      return jsonResponse(origin, {error: 'Not found.'}, 404);
    }
    if (request.method !== 'GET' && request.method !== 'POST') {
      return jsonResponse(origin, {error: 'Method not allowed.'}, 405);
    }

    const rateLimiter =
      request.method === 'POST'
        ? env.FEEDBACK_WRITE_LIMITER
        : env.FEEDBACK_READ_LIMITER;
    const clientIp = request.headers.get('CF-Connecting-IP');
    if (!clientIp) {
      return jsonResponse(origin, {error: 'Request rejected.'}, 403);
    }
    const rate = await rateLimiter.limit({key: clientIp});
    if (!rate.success) {
      return jsonResponse(origin, {error: 'Please try again shortly.'}, 429);
    }

    try {
      if (request.method === 'GET') {
        const pageId = url.searchParams.get('pageId');
        if (!validPageId(pageId)) {
          return jsonResponse(origin, {error: 'Invalid page.'}, 400);
        }
        return jsonResponse(origin, {
          helpful: await helpfulCount(env.DB, pageId),
        });
      }

      if (request.headers.get('Content-Type')?.split(';')[0] !== 'application/json') {
        return jsonResponse(origin, {error: 'Invalid request.'}, 415);
      }
      const bodyText = await request.text();
      if (bodyText.length > 4096) {
        return jsonResponse(origin, {error: 'Invalid request.'}, 413);
      }

      let body;
      try {
        body = JSON.parse(bodyText);
      } catch {
        return jsonResponse(origin, {error: 'Invalid request.'}, 400);
      }
      if (
        !body ||
        typeof body !== 'object' ||
        Array.isArray(body) ||
        !validPageId(body.pageId) ||
        !VISITOR_ID_PATTERN.test(body.visitorId ?? '') ||
        (body.choice !== 'helpful' && body.choice !== 'not_helpful') ||
        typeof body.turnstileToken !== 'string' ||
        body.turnstileToken.length > 2048
      ) {
        return jsonResponse(origin, {error: 'Invalid request.'}, 400);
      }
      if (!env.TURNSTILE_SECRET_KEY || !env.VOTER_HASH_SECRET) {
        return jsonResponse(origin, {error: 'Feedback is unavailable.'}, 503);
      }
      if (!(await verifyTurnstile(body.turnstileToken, env))) {
        return jsonResponse(origin, {error: 'Verification failed.'}, 403);
      }

      const voterHash = await hashVisitor(
        body.pageId,
        body.visitorId,
        env.VOTER_HASH_SECRET,
      );
      await env.DB.prepare(
        "INSERT INTO page_feedback (page_id, voter_hash, choice) VALUES (?, ?, ?) ON CONFLICT (page_id, voter_hash) DO UPDATE SET choice = excluded.choice, updated_at = CURRENT_TIMESTAMP",
      )
        .bind(body.pageId, voterHash, body.choice)
        .run();

      return jsonResponse(origin, {
        helpful: await helpfulCount(env.DB, body.pageId),
      });
    } catch {
      return jsonResponse(origin, {error: 'Feedback is temporarily unavailable.'}, 503);
    }
  },
};
