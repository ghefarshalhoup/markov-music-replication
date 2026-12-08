import { useEffect } from 'react';
import { ROUTES, RESEARCHER, researcherShortcut } from './routes.js';

/** The front door: the study or the explorer, plus a quiet link to the researcher area. */
export default function Home() {
  useEffect(() => researcherShortcut(() => { window.location.href = RESEARCHER; }), []);

  return (
    <main className="home animate__animated animate__fadeInUp">
      <h1>Melodies by people and by machines</h1>
      <p className="lead">A research project on generating melodies with Markov models and reinforcement learning.</p>
      <div className="home__cards">
        <a className="home__card" href={ROUTES.study}>
          <span className="eyebrow">Listening study</span>
          <strong>Start a study session</strong>
          <span className="muted">About 10 minutes. The researcher sets it up, then you listen to 17 short clips and answer three questions about each.</span>
          <span className="home__go" aria-hidden="true">→</span>
        </a>
        <a className="home__card home__card--soft" href={ROUTES.explore}>
          <span className="eyebrow">Music explorer</span>
          <strong>Explore the music</strong>
          <span className="muted">Browse melodies by how they were made, or play "Human or AI?" and see how well you can tell.</span>
          <span className="home__go" aria-hidden="true">→</span>
        </a>
      </div>
      <p className="home__foot"><a className="link" href={RESEARCHER}>Researcher</a></p>
    </main>
  );
}
