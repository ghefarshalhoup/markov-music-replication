// Saving game rounds. Every write goes into an outbox in this browser first and is then sent in order,
// so a guess made while the server is briefly down is sent later. The server stores each guess once
// under (round, card number), so sending one twice is harmless.

const OUTBOX = 'explore-outbox';
const PLAYER = 'explore-player';

const read = (k, fallback) => { try { return JSON.parse(localStorage.getItem(k)) ?? fallback; } catch { return fallback; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode: no backup */ } };

async function post(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(data.error || `server answered ${r.status}`); e.status = r.status; throw e; }
  return data;
}

let flushing = null;
/** Send everything waiting, oldest first. Refused items (4xx) are dropped; unreachable ones wait. */
export function flush() {
  if (flushing) return flushing;
  flushing = (async () => {
    for (;;) {
      const box = read(OUTBOX, []);
      if (!box.length) break;
      try {
        await post(box[0].url, box[0].body);
      } catch (e) {
        if (!e.status || e.status >= 500) break;      // offline: keep it for later
        console.warn('game item refused:', e.message);
      }
      write(OUTBOX, read(OUTBOX, []).slice(1));
    }
  })().finally(() => { flushing = null; });
  return flushing;
}

export const pending = () => read(OUTBOX, []).length;

export function queue(url, body) {
  write(OUTBOX, [...read(OUTBOX, []), { url, body }]);
  return flush();
}

export const savedPlayer = () => read(PLAYER, null);
export const forgetPlayer = () => { try { localStorage.removeItem(PLAYER); } catch { /* ignore */ } };

export async function newPlayer(nickname) {
  const p = await post('/api/game/player', { nickname });
  write(PLAYER, p);
  return p;
}

export const newRound = (playerId) => post('/api/game/round', { player_id: playerId });
export const deal = (rid, ids) => queue(`/api/game/round/${rid}/deal`, { clip_ids: ids });
export const guess = (rid, g) => queue(`/api/game/round/${rid}/guess`, g);

export async function endRound(rid, reason) {
  const url = `/api/game/round/${rid}/end`;
  await flush();
  if (pending()) { queue(url, { reason }); return null; }   // offline: the end is sent later; the page reports itself
  try {
    return await post(url, { reason });
  } catch (e) {
    if (!e.status || e.status >= 500) { queue(url, { reason }); return null; }
    throw e;
  }
}

export async function gameState() {
  const r = await fetch('/api/game/state');
  if (!r.ok) throw new Error(`server answered ${r.status}`);
  return r.json();
}
