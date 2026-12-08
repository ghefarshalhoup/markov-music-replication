import { createRoot } from 'react-dom/client';
import '@fontsource/inter/400.css';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import '@fontsource/inter/700.css';
import 'animate.css';
import './styles/main.css';
import './styles/explore.css';
import App from './App.jsx';
import ExploreApp from './explore/ExploreApp.jsx';
import Home from './shell/Home.jsx';
import { ROUTES, currentRoute, studyLocked } from './shell/routes.js';

const TITLES = { home: 'Melodies', study: 'Listening Study', explore: 'Music explorer' };

async function start() {
  let route = currentRoute();
  // study lock: while a participant session is open, only the study can be shown
  if (route !== 'study' && (await studyLocked())) {
    window.location.replace(ROUTES.study);
    return;
  }
  document.title = TITLES[route];
  const page = { study: <App />, explore: <div className="app"><ExploreApp /></div>, home: <div className="app"><Home /></div> }[route];
  createRoot(document.getElementById('root')).render(page);
}

start();
