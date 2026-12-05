import { createRoot } from 'react-dom/client';
import '@fontsource/inter/400.css';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import '@fontsource/inter/700.css';
import 'animate.css';
import './styles/main.css';
import App from './App.jsx';
import ExploreApp from './explore/ExploreApp.jsx';

// /explore is the music explorer (its own clips); everything else is the listening test.
const explore = window.location.pathname.replace(/\/+$/, '') === '/explore';
if (explore) document.title = 'Music explorer';
createRoot(document.getElementById('root')).render(explore ? <div className="app"><ExploreApp /></div> : <App />);
