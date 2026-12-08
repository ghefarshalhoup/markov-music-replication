import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import TrackCard from './TrackCard.jsx';
import GameStart from './GameStart.jsx';
import RoundReport from './RoundReport.jsx';
import { ROUTES, RESEARCHER, researcherShortcut } from '../shell/routes.js';
import { useSharedPlayer } from './useSharedPlayer.js';
import * as api from './gameApi.js';
import '../styles/explore.css';

// The music explorer: its own clips, never the listening test's.
// Library: one column per way of making a melody. Game: open-ended rounds of "human or AI?", saved to
// explore.sqlite. The results are in the researcher area (Ctrl + Shift + L), not here.

const KINDS = ['real', 'baseline', 'mdp'];           // only the three main conditions play in the game
const DEAL = 2;                                       // cards of each kind per deal (6 cards)
const reduced = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

function shuffle(list) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** New cards the round has not dealt yet, balanced across the three kinds. */
function drawMore(clips, dealt) {
  const seen = new Set(dealt);
  return shuffle(KINDS.flatMap((k) => shuffle(clips.filter((c) => c.column === k && !seen.has(c.id))).slice(0, DEAL)))
    .map((c) => c.id);
}

/** The same report the server gives, worked out here when the server cannot be reached. */
function localReport(guesses, byId) {
  const by = Object.fromEntries(KINDS.map((k) => [k, { heard: 0, right: 0, called_human: 0 }]));
  const list = Object.entries(guesses);
  list.forEach(([id, g]) => {
    const b = by[byId[id].column];
    b.heard += 1;
    b.right += g.correct ? 1 : 0;
    b.called_human += g.guess === 'human' ? 1 : 0;
  });
  const ms = list.reduce((s, [, g]) => s + g.listened_ms, 0);
  return { guessed: list.length, right: list.filter(([, g]) => g.correct).length, by_kind: by,
           mean_listened_s: list.length ? Math.round(ms / list.length / 100) / 10 : null, offline: true };
}

export default function ExploreApp() {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(null);
  const [mode, setMode] = useState('library');
  const [stage, setStage] = useState('start');      // game: start | play | report
  const [player, setPlayer] = useState(() => api.savedPlayer());
  const [round, setRound] = useState(null);
  const [dealt, setDealt] = useState([]);
  const [guesses, setGuesses] = useState({});
  const [report, setReport] = useState(null);
  const [flipped, setFlipped] = useState(() => new Set());
  const [heard, setHeard] = useState(() => new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const player$ = useSharedPlayer();
  const cards = useRef(new Map());
  const before = useRef(null);
  const board = useRef(null);
  const listened = useRef({});

  useEffect(() => {
    fetch('/api/explore')
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`server answered ${r.status}`))))
      .then(setData)
      .catch((e) => setFailed(e.message));
    api.flush();
  }, []);

  // how much of each card has been played; a card counts as heard once half of it has played
  useEffect(() => {
    const { id, progress, status } = player$;
    if (!id) return;
    const p = status === 'ended' ? 1 : progress;
    listened.current[id] = Math.max(listened.current[id] ?? 0, p);
    if (p >= 0.5 && !heard.has(id)) setHeard((h) => new Set(h).add(id));
  }, [player$.id, player$.progress, player$.status, heard]);

  // FLIP: every card that stays on screen slides from where it was to where it is now
  useLayoutEffect(() => {
    const old = before.current;
    before.current = null;
    if (!old || reduced()) return;
    let i = 0;
    cards.current.forEach((el, id) => {
      const now = el.getBoundingClientRect();
      const was = old.get(id);
      if (was && was.left === now.left && was.top === now.top) return;
      const delay = Math.min(i++ * 22, 400);
      if (was) {
        el.animate([{ transform: `translate(${was.left - now.left}px, ${was.top - now.top}px)` }, { transform: 'none' }],
                   { duration: 700, delay, easing: 'cubic-bezier(0.2, 0.7, 0.2, 1)', fill: 'backwards' });
      } else {
        el.animate([{ opacity: 0, transform: 'scale(0.92)' }, { opacity: 1, transform: 'none' }],
                   { duration: 420, delay, easing: 'ease-out', fill: 'backwards' });
      }
    });
  }, [mode, stage, dealt]);

  const snapshot = () => {
    const m = new Map();
    cards.current.forEach((el, id) => m.set(id, el.getBoundingClientRect()));
    before.current = m;
  };

  /** Fade out what is leaving, then switch. Never waits longer than the fade (a hidden tab pauses it). */
  const fadeOut = async (keep) => {
    if (reduced() || !board.current) return;
    const leaving = [...board.current.querySelectorAll('.col__head, .tcard')].filter((el) => !keep.has(el.dataset.id));
    const fades = leaving.map((el) => el.animate([{ opacity: 1 }, { opacity: 0, transform: 'scale(0.94)' }],
                                                 { duration: 260, easing: 'ease-in', fill: 'forwards' }));
    await Promise.race([Promise.all(fades.map((f) => f.finished)), new Promise((r) => setTimeout(r, 320))]);
  };

  const resetRound = () => {
    setFlipped(new Set());
    setGuesses({});
    setHeard(new Set());
    setReport(null);
    listened.current = {};
  };

  const goLibrary = useCallback(async () => {
    if (busy || !data) return;
    setBusy(true);
    player$.stop();
    if (stage === 'play' && round && Object.keys(guesses).length) await endRound('player ended', true);
    await fadeOut(new Set(data.clips.map((c) => c.id)));
    snapshot();
    resetRound();
    setRound(null);
    setDealt([]);
    setStage('start');
    setMode('library');
    setBusy(false);
  }, [busy, data, stage, round, guesses]);           // eslint-disable-line react-hooks/exhaustive-deps

  const goGame = async () => {
    if (busy) return;
    player$.stop();
    await fadeOut(new Set());
    resetRound();
    setRound(null);
    setDealt([]);
    setStage('start');
    setMode('game');
  };

  const goResearcher = async () => {
    if (busy) return;
    player$.stop();
    if (stage === 'play' && round && Object.keys(guesses).length) await endRound('player ended', true);
    window.location.href = RESEARCHER;
  };
  const researcher = useRef(goResearcher);
  researcher.current = goResearcher;
  useEffect(() => researcherShortcut(() => researcher.current()), []);

  /** Start a round: a player first (nickname optional, once per visitor), then a round on the server. */
  const startRound = async (nickname) => {
    setBusy(true);
    setError(null);
    try {
      let p = player;
      if (!p || nickname !== undefined) p = await api.newPlayer(nickname ?? '');
      setPlayer(p);
      const r = await api.newRound(p.player_id);
      const first = drawMore(data.clips, []);
      resetRound();
      snapshot();
      setRound(r.round_id);
      setDealt(first);
      setStage('play');
      api.deal(r.round_id, first);
    } catch (e) {
      setError(`Could not start a round: ${e.message}. Is the server running?`);
    } finally {
      setBusy(false);
    }
  };

  const newPlayer = () => {
    api.forgetPlayer();
    setPlayer(null);
    resetRound();
    setRound(null);
    setDealt([]);
    setStage('start');
  };

  const dealMore = () => {
    const more = drawMore(data.clips, dealt);
    if (!more.length) return;
    snapshot();
    setDealt((d) => [...d, ...more]);
    api.deal(round, more);
  };

  const endRound = async (reason, quiet = false) => {
    player$.stop();
    const byId = Object.fromEntries(data.clips.map((c) => [c.id, c]));
    let r = null;
    try { r = await api.endRound(round, reason); } catch { r = null; }
    if (quiet) return;
    setReport({ ...(r ?? localReport(guesses, byId)), reason });
    setStage('report');
  };

  const flip = (id) => setFlipped((f) => { const n = new Set(f); n.has(id) ? n.delete(id) : n.add(id); return n; });

  const makeGuess = (id, value) => {
    const clip = data.clips.find((c) => c.id === id);
    const g = { guess: value, correct: (value === 'human') === (clip.column === 'real'),
                listened_ms: Math.round((listened.current[id] ?? 0) * clip.seconds * 1000) };
    setGuesses((all) => ({ ...all, [id]: g }));
    api.guess(round, { position: dealt.indexOf(id) + 1, clip_id: id, guess: value, listened_ms: g.listened_ms,
                       answered_at: new Date().toISOString() });
    if (player$.id === id) player$.stop();
    setTimeout(() => setFlipped((f) => new Set(f).add(id)), 180);
  };

  const gameTotal = data ? data.clips.filter((c) => KINDS.includes(c.column)).length : 0;
  const allGuessed = dealt.length > 0 && dealt.every((id) => guesses[id]);
  const allHeard = allGuessed && dealt.length >= gameTotal;

  // every game card dealt and guessed: the round ends by itself
  useEffect(() => {
    if (mode === 'game' && stage === 'play' && allHeard) setTimeout(() => endRound('all heard'), 900);
  }, [allHeard]);                                      // eslint-disable-line react-hooks/exhaustive-deps

  if (failed) {
    return (
      <div className="explore"><p className="notice notice--error">
        The explorer clips are not available ({failed}). Run <code>python -I scripts/make_listening_clips.py --explore</code>, then restart the server.
      </p></div>
    );
  }
  if (!data) return <div className="explore"><p className="muted">Loading…</p></div>;

  const byId = Object.fromEntries(data.clips.map((c) => [c.id, c]));
  const columns = Object.fromEntries(data.columns.map((c) => [c.key, c]));
  const setRef = (id) => (el) => (el ? cards.current.set(id, el) : cards.current.delete(id));
  const card = (clip, extra = {}) => (
    <TrackCard key={clip.id} ref={setRef(clip.id)} clip={clip} column={columns[clip.column]} player={player$}
               flipped={flipped.has(clip.id)} onFlip={() => flip(clip.id)} {...extra} />
  );
  const guessed = Object.keys(guesses).length;
  const right = Object.values(guesses).filter((g) => g.correct).length;
  const tab = (key, label, go) => (
    <button type="button" role="tab" aria-selected={mode === key} className={`segmented__option ${mode === key ? 'is-selected' : ''}`}
            onClick={mode === key ? undefined : go} disabled={busy}>{label}</button>
  );

  return (
    <div className="explore">
      <header className="explore__top">
        <a className="brand brand--inline brand--link" href={ROUTES.home}><span className="brand__dot" />Music explorer</a>
        <div className="segmented" role="tablist" aria-label="Mode">
          {tab('library', 'Library', goLibrary)}
          {tab('game', 'Game', goGame)}
        </div>
      </header>

      {mode === 'library' && (
        <section className="explore__intro">
          <h1>How were these melodies made?</h1>
          <p className="lead">Each column is one way of making a melody. Click a card to play it, and flip it to see how it was made.</p>
          <button type="button" className="button button--primary" onClick={goGame} disabled={busy}>Randomize and play the game</button>
        </section>
      )}

      {mode === 'game' && stage === 'start' && (
        <GameStart player={player} busy={busy} error={error} onStart={startRound} onNewPlayer={newPlayer} />
      )}

      {mode === 'game' && stage === 'play' && (
        <section className="explore__intro">
          <h1>Human or AI?</h1>
          <p className="lead">Play a track, then guess who made it. Stop whenever you like.</p>
          <div className="scorebar" aria-live="polite">
            <span className="scorebar__who">{player?.nickname || player?.player_id}</span>
            <span><strong>{guessed}</strong> guessed</span>
            <span><strong>{right}</strong> right</span>
            <span className="scorebar__actions">
              {allGuessed && dealt.length < gameTotal && (
                <button type="button" className="button button--primary" onClick={dealMore}>Deal more</button>
              )}
              <button type="button" className="button" onClick={() => endRound('player ended')} disabled={busy}>End round</button>
            </span>
          </div>
        </section>
      )}

      {mode === 'game' && stage === 'report' && report && (
        <RoundReport report={report} player={player} onAgain={() => startRound()} onNewPlayer={newPlayer} onLibrary={goLibrary} />
      )}

      {(mode === 'library' || (mode === 'game' && stage === 'play')) && (
        <div ref={board} className={`board board--${mode}`}>
          {mode === 'library'
            ? data.columns.map((col) => (
              <section key={col.key} className="col" style={{ '--col': `var(--col-${col.key})` }} aria-label={col.title}>
                <header className="col__head" data-id={`head-${col.key}`}>
                  <h2><span className="dot" />{col.title}</h2>
                  {(col.key === 'mdp4x' || col.key === 'noleash') && <p className="col__note">Extra: what goes wrong</p>}
                </header>
                <div className="col__cards">{data.clips.filter((c) => c.column === col.key).map((c) => card(c))}</div>
              </section>
            ))
            : dealt.map((id, i) => card(byId[id], {
              game: true, label: `Track ${i + 1}`, guess: guesses[id]?.guess, heard: heard.has(id), onGuess: (v) => makeGuess(id, v),
            }))}
        </div>
      )}
    </div>
  );
}
