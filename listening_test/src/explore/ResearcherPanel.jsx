import { useCallback, useEffect, useState } from 'react';
import * as api from './gameApi.js';

const pct = (a, b) => (b ? `${Math.round((100 * a) / b)}%` : '–');

/** The game's results: counts, anything still waiting in this browser, and the CSV downloads. */
export default function ResearcherPanel({ embedded = false }) {
  const [state, setState] = useState(null);
  const [offline, setOffline] = useState(false);
  const [waiting, setWaiting] = useState(api.pending());

  const refresh = useCallback(async () => {
    await api.flush();
    setWaiting(api.pending());
    try { setState(await api.gameState()); setOffline(false); } catch { setOffline(true); }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const Stat = ({ value, label }) => (
    <div className="stat"><span className="stat__value">{value ?? '–'}</span><span className="stat__label">{label}</span></div>
  );

  return (
    <section className={embedded ? 'researcher researcher--embedded' : 'researcher explore__intro'}>
      {!embedded && <h1>Game results</h1>}
      <p className={embedded ? 'muted small' : 'lead'}>Saved in <code>results/listening/explore.sqlite</code>, apart from the listening study.</p>
      {offline && <p className="notice notice--error">The local server is not reachable.</p>}
      {waiting > 0 && (
        <p className="notice">
          {waiting} item(s) are waiting in this browser to be saved.{' '}
          <button type="button" className="link" onClick={refresh}>Send now</button>
        </p>
      )}
      <div className="stats">
        <Stat value={state?.players} label="Players" />
        <Stat value={state?.rounds} label="Rounds" />
        <Stat value={state?.guesses} label="Guesses" />
        <Stat value={state ? pct(state.right, state.guesses) : null} label="Right overall" />
      </div>
      <h2>Download</h2>
      <div className="downloads">
        <a className="button button--primary" href="/api/export/game_guesses.csv" download>Every guess (CSV)</a>
        <a className="button" href="/api/export/game_rounds.csv" download>Rounds (CSV)</a>
        <a className="button" href="/api/export/game_players.csv" download>Players (CSV)</a>
      </div>
      <p className="muted small">
        Each guess is one row with the player, round, card, who really made it, the guess, whether it was right and how long they listened.
        Rounds and players add up those rows.
      </p>
      <div className="actions"><button type="button" className="button button--quiet" onClick={refresh}>Refresh</button></div>
    </section>
  );
}
