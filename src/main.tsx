import './safe-schemas';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './ui/App';
import './ui/styles.css';
import { session, startCourse, startDive } from './game/session';
import { recordScan, useGame } from './game/store';

// Automated browsers can look inside the game, which lets the tests check what is really happening.
if (navigator.webdriver)
  Object.assign(window, { __deepwonder: { session, useGame, startCourse, startDive, recordScan } });

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
