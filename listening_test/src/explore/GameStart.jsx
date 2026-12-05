import { useState } from 'react';

/** Before a round: a nickname (optional, asked once per visitor) or "continue as …". */
export default function GameStart({ player, busy, error, onStart, onNewPlayer }) {
  const [name, setName] = useState('');
  const who = player?.nickname || player?.player_id;

  return (
    <section className="explore__intro gamestart animate__animated animate__fadeInUp">
      <h1>Human or AI?</h1>
      <p className="lead">
        Play a track, guess who made it, and the card flips to show the answer. Play as many as you like, then end the round to see how you did.
      </p>
      {error && <p className="notice notice--error">{error}</p>}
      {player ? (
        <div className="actions">
          <button type="button" className="button button--primary" onClick={() => onStart()} disabled={busy}>
            Start a round as {who}
          </button>
          <button type="button" className="button button--quiet" onClick={onNewPlayer} disabled={busy}>New player</button>
        </div>
      ) : (
        <form className="form" onSubmit={(e) => { e.preventDefault(); onStart(name); }}>
          <label className="field">
            <span className="field__label">Your nickname <span className="muted">(optional)</span></span>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} autoComplete="off"
                   placeholder="For example Anna" />
            <span className="field__help">It is only used to group your rounds. Leave it empty to play without one.</span>
          </label>
          <div className="actions">
            <button type="submit" className="button button--primary" disabled={busy}>Start the game</button>
          </div>
        </form>
      )}
    </section>
  );
}
