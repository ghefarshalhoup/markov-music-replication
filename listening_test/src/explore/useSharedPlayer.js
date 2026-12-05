import { useCallback, useEffect, useRef, useState } from 'react';

// One audio element for the whole board: starting a card stops whichever card was playing.
// Unlike the test's player, seeking and replaying are free here; nothing is recorded.

export function useSharedPlayer() {
  const audio = useRef(null);
  const [state, setState] = useState({ id: null, status: 'idle', progress: 0, error: null });
  const latest = useRef(state);
  latest.current = state;

  useEffect(() => {
    const a = new Audio();
    a.preload = 'auto';
    audio.current = a;
    const on = {
      playing: () => setState((s) => ({ ...s, status: 'playing', error: null })),
      pause: () => setState((s) => (a.ended ? s : { ...s, status: 'paused' })),
      ended: () => setState((s) => ({ ...s, status: 'ended', progress: 1 })),
      timeupdate: () => setState((s) => ({ ...s, progress: a.duration ? a.currentTime / a.duration : 0 })),
      error: () => setState((s) => (s.id ? { ...s, status: 'error', error: 'Could not load this track.' } : s)),
    };
    Object.entries(on).forEach(([k, fn]) => a.addEventListener(k, fn));
    return () => {
      Object.entries(on).forEach(([k, fn]) => a.removeEventListener(k, fn));
      a.pause();
      a.removeAttribute('src');
    };
  }, []);

  const toggle = useCallback(async (id) => {
    const a = audio.current;
    if (!a) return;
    const current = latest.current;
    if (current.id === id && current.status === 'playing') { a.pause(); return; }
    if (current.id !== id) {
      a.pause();
      a.src = `/explore/${id}.mp3`;
      setState({ id, status: 'loading', progress: 0, error: null });
    } else if (a.ended) {
      a.currentTime = 0;
    }
    try {
      await a.play();
    } catch {
      setState((s) => ({ ...s, status: 'error', error: 'Playback did not start. Try again.' }));
    }
  }, []);

  const stop = useCallback(() => {
    const a = audio.current;
    if (a) { a.pause(); a.removeAttribute('src'); a.load(); }
    setState({ id: null, status: 'idle', progress: 0, error: null });
  }, []);

  return { ...state, toggle, stop };
}
