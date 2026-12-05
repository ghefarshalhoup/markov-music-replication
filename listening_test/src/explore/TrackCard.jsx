import { forwardRef } from 'react';
import PianoRoll from './PianoRoll.jsx';

const PlayIcon = () => (<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z" /></svg>);
const PauseIcon = () => (<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z" /></svg>);

const SHORT = { real: 'Human', baseline: 'Markov', mdp: 'MDP', mdp4x: 'MDP 4×', noleash: 'No leash' };

function Badge({ ok, children }) {
  return <span className={`badge ${ok ? 'badge--yes' : 'badge--no'}`}>{ok ? '✓' : '✗'} {children}</span>;
}

/**
 * One song. Front: click to play. Back (flip): how it was made.
 * In the game the front hides everything that could give the answer away, and the player guesses
 * "Human" or "AI" after listening; the card then flips to show the answer.
 */
const TrackCard = forwardRef(function TrackCard({ clip, column, game, label, player, flipped, onFlip, guess, onGuess, heard }, ref) {
  const active = player.id === clip.id;
  const playing = active && player.status === 'playing';
  const human = clip.column === 'real';
  const right = guess && (guess === 'human') === human;
  const name = game ? label : `${SHORT[clip.column] ?? column.title} ${clip.number}`;

  return (
    <article ref={ref} className={`tcard ${flipped ? 'is-flipped' : ''} ${active ? 'is-active' : ''}`}
             style={{ '--col': `var(--col-${clip.column})` }} data-id={clip.id}>
      <div className="tcard__inner">
        <div className="tcard__face tcard__front" aria-hidden={flipped}>
          <button type="button" className="tcard__play" onClick={() => player.toggle(clip.id)} tabIndex={flipped ? -1 : 0}
                  aria-label={`${playing ? 'Pause' : 'Play'} ${name}`}>
            <span className="tcard__name">{name}</span>
            {game
              ? <span className="tcard__mystery" aria-hidden="true">?</span>
              : <PianoRoll roll={clip.roll} length={clip.sixteenths} color="var(--col)" progress={active ? player.progress : 0} />}
            <span className="tcard__icon">{playing ? <PauseIcon /> : <PlayIcon />}</span>
          </button>
          {active && player.error && <p className="tcard__error">{player.error}</p>}
          {game && !guess ? (
            <div className="tcard__guess" role="group" aria-label={`Who made ${name}?`}>
              <button type="button" className="chip" disabled={!heard} onClick={() => onGuess('human')}>Human</button>
              <button type="button" className="chip" disabled={!heard} onClick={() => onGuess('ai')}>AI</button>
              {!heard && <span className="tcard__tip">Listen first</span>}
            </div>
          ) : (
            <button type="button" className="tcard__flip" onClick={onFlip} tabIndex={flipped ? -1 : 0}>Details ↻</button>
          )}
          <div className="tcard__progress" style={{ transform: `scaleX(${active ? player.progress : 0})` }} />
        </div>

        <div className="tcard__face tcard__back" aria-hidden={!flipped}>
          {game && guess && (
            <p className={`verdict ${right ? 'verdict--right' : 'verdict--wrong'}`}>
              {right ? 'Right!' : 'Not quite.'} {human ? 'A human wrote this.' : 'This was generated.'}
            </p>
          )}
          <p className="tcard__method"><span className="dot" />{column.title}</p>
          <p className="tcard__how">{column.how}</p>
          <p className="tcard__source">{clip.source}</p>
          <div className="badges">
            <Badge ok={clip.ends_on_c}>ends on C</Badge>
            <Badge ok={clip.ends_long}>ends long</Badge>
            {clip.accent !== null && <span className="badge">beat accent {clip.accent > 0 ? '+' : ''}{clip.accent}</span>}
          </div>
          <button type="button" className="tcard__flip" onClick={onFlip} tabIndex={flipped ? 0 : -1}>↻ Back</button>
        </div>
      </div>
    </article>
  );
});

export default TrackCard;
