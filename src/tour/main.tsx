import { StrictMode, useState, useSyncExternalStore, type ComponentType } from 'react';
import { createPortal } from 'react-dom';
import { createRoot } from 'react-dom/client';
import { CalmDemo } from './CalmDemo';
import { DepthDemo } from './DepthDemo';
import { MapDemo } from './MapDemo';
import { ReadingDemo } from './ReadingDemo';
import { ScanDemo } from './ScanDemo';
import './tour.css';

// scripts/build-pages.mjs writes the page and all its words. This only adds the moving pictures to it.
const DEMOS: Record<string, ComponentType<{ moving: boolean }>> = {
  scan: ScanDemo,
  depth: DepthDemo,
  map: MapDemo,
  reading: ReadingDemo,
  calm: CalmDemo,
};
const slots = [...document.querySelectorAll<HTMLElement>('[data-demo]')];

const less = matchMedia('(prefers-reduced-motion: reduce)');
const useLessMotion = () =>
  useSyncExternalStore(
    (on) => {
      less.addEventListener('change', on);
      return () => less.removeEventListener('change', on);
    },
    () => less.matches,
  );

function Tour({ button }: { button: HTMLElement }) {
  const [stopped, setStopped] = useState(false);
  const moving = !useLessMotion() && !stopped;
  return (
    <>
      {createPortal(
        // Pictures that move by themselves need a way to stop them. With reduced motion they never start.
        less.matches ? null : (
          <button type="button" className="still" onClick={() => setStopped(!stopped)}>
            {stopped ? 'Play the moving pictures' : 'Stop the moving pictures'}
          </button>
        ),
        button,
      )}
      {slots.map((slot) => {
        const Demo = DEMOS[slot.dataset.demo!];
        return Demo && createPortal(<Demo moving={moving} />, slot, slot.dataset.demo);
      })}
    </>
  );
}

const button = document.getElementById('tour-motion');
if (button)
  createRoot(document.createElement('div')).render(
    <StrictMode>
      <Tour button={button} />
    </StrictMode>,
  );
