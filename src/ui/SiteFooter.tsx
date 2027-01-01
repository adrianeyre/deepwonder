import { useRef } from 'react';
import { t, type UiKey } from '../content';
import { openPanel } from '../game/store';
import { useHeight } from './height';

export const REPOSITORY = 'https://github.com/adrianeyre/deepwonder';
export const TITLES = {
  changelog: 'changelog',
  privacy: 'privacyPolicy',
  terms: 'terms',
  cookies: 'cookiePolicy',
  accessibility: 'accessibility',
} as const satisfies Record<string, UiKey>;
export type PolicyId = keyof typeof TITLES;
export const isPolicy = (id: string | null): id is PolicyId => !!id && id in TITLES;

const Opens = ({ id, children }: { id: PolicyId; children: React.ReactNode }) => (
  <li>
    <button type="button" aria-haspopup="dialog" onClick={() => openPanel('policy', id)}>
      {children}
    </button>
  </li>
);

/** Stays at the bottom of every screen except a Dive, which fills the whole window. */
export function SiteFooter() {
  const ref = useRef<HTMLElement>(null);
  // It takes more lines on a narrow screen or with large text, so the pages above it need its real height.
  useHeight(ref, '--footer');
  return (
    <footer ref={ref} className="site-footer">
      <nav aria-label={t('aboutSite')}>
        <ul>
          <li>
            <a href={REPOSITORY} target="_blank" rel="noopener noreferrer">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
                <path d="M12 .5a11.5 11.5 0 0 0-3.64 22.42c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.36-3.88-1.36-.53-1.34-1.3-1.7-1.3-1.7-1.06-.72.08-.71.08-.71 1.17.08 1.79 1.2 1.79 1.2 1.04 1.79 2.73 1.27 3.4.97.1-.76.41-1.27.74-1.56-2.55-.29-5.24-1.28-5.24-5.7 0-1.26.45-2.29 1.2-3.1-.12-.29-.52-1.46.11-3.05 0 0 .98-.31 3.2 1.18a11.1 11.1 0 0 1 5.82 0c2.22-1.5 3.2-1.18 3.2-1.18.63 1.59.23 2.76.11 3.05.75.81 1.2 1.84 1.2 3.1 0 4.43-2.7 5.41-5.26 5.69.42.36.8 1.08.8 2.18v3.23c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5z" />
              </svg>
              {t('websiteDesign')}
              <span className="visually-hidden">, {t('opensNewTab')}</span>
            </a>
          </li>
          <Opens id="changelog">
            {t('version', { v: __APP_VERSION__ })}
            <span className="visually-hidden">, {t('changelog')}</span>
          </Opens>
          <Opens id="privacy">{t('privacyPolicy')}</Opens>
          <Opens id="terms">{t('terms')}</Opens>
          <Opens id="cookies">{t('cookiePolicy')}</Opens>
          <Opens id="accessibility">{t('accessibility')}</Opens>
        </ul>
      </nav>
    </footer>
  );
}
