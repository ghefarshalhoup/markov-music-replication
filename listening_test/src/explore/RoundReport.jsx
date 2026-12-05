import { useEffect, useRef } from 'react';
import { completionBurst } from '../animations/microInteractions.js';

const pct = (a, b) => (b ? `${Math.round((100 * a) / b)}%` : '–');

/** The quick report after a round. */
export default function RoundReport({ report, player, onAgain, onNewPlayer, onLibrary }) {
  const ref = useRef(null);
  useEffect(() => { const t = setTimeout(() => completionBurst(ref.current), 250); return () => clearTimeout(t); }, []);
  const { guessed, right, by_kind: by } = report;
  const who = player?.nickname || player?.player_id;

  const rows = [
    { label: 'Human songs you recognised', a: by.real.right, b: by.real.heard },
    { label: 'Markov-chain tracks that fooled you', a: by.baseline.called_human, b: by.baseline.heard },
    { label: 'MDP tracks that fooled you', a: by.mdp.called_human, b: by.mdp.heard },
  ];

  return (
    <section ref={ref} className="report animate__animated animate__fadeInUp" aria-live="polite">
      <span className="eyebrow">{report.reason === 'all heard' ? 'You heard every track' : 'Round over'}{who ? ` · ${who}` : ''}</span>
      {guessed ? (
        <>
          <h1>{right} of {guessed} right <span className="report__pct">{pct(right, guessed)}</span></h1>
          <ul className="report__rows">
            {rows.map((r) => (
              <li key={r.label}>
                <span>{r.label}</span>
                <strong>{r.b ? `${r.a} of ${r.b}` : 'none heard'}</strong>
                <span className="report__bar"><span style={{ transform: `scaleX(${r.b ? r.a / r.b : 0})` }} /></span>
              </li>
            ))}
          </ul>
          {report.mean_listened_s !== null && (
            <p className="muted small">On average you listened {report.mean_listened_s} seconds before guessing.</p>
          )}
        </>
      ) : (
        <h1>No guesses this round.</h1>
      )}
      {report.offline && <p className="notice">The server could not be reached. Your guesses are kept in this browser and will be saved when it is back.</p>}
      <div className="actions">
        <button type="button" className="button button--primary" onClick={onAgain}>Play again</button>
        <button type="button" className="button" onClick={onNewPlayer}>New player</button>
        <button type="button" className="button button--quiet" onClick={onLibrary}>Back to library</button>
      </div>
    </section>
  );
}
