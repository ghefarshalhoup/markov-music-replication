import { storage } from '../services/storage.js';

// One app, three addresses:
//   /          home: pick the study or the explorer
//   /study     the listening study (participants), with the researcher area (Ctrl + Shift + L)
//   /explore   the music explorer (library and game)
// While a study session is open in this browser, home and the explorer send everyone back to the study,
// so a participant cannot wander into the explorer and learn what generated melodies sound like.

export const ROUTES = { home: '/', study: '/study', explore: '/explore' };
export const RESEARCHER = '/study?researcher';

export function currentRoute() {
  const path = window.location.pathname.replace(/\/+$/, '') || '/';
  if (path === '/study') return 'study';
  if (path === '/explore') return 'explore';
  return 'home';
}

/** True while a participant session is open here (cleared only by "Start next participant"). */
export async function studyLocked() {
  try { return Boolean(await storage.getActive()); } catch { return false; }
}

/** Ctrl + Shift + L opens the researcher area from anywhere. */
export function researcherShortcut(onOpen) {
  const onKey = (e) => {
    if (e.ctrlKey && e.shiftKey && (e.key === 'L' || e.key === 'l')) {
      e.preventDefault();
      onOpen();
    }
  };
  window.addEventListener('keydown', onKey);
  return () => window.removeEventListener('keydown', onKey);
}
