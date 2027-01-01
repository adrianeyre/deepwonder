import policies from '../../content/policies.json';
import changelog from '../../CHANGELOG.md?raw';
import { t } from '../content';
import { openPanel } from '../game/store';
import { Markdown, inline } from './markdown';
import { Button, Panel } from './kit';
import { TITLES, type PolicyId } from './SiteFooter';

interface Section {
  heading: string;
  text?: string[];
  list?: string[];
}
/** A page that the footer opens: a policy, or the list of what changed in each version. */
export default function Policy({ id }: { id: PolicyId }) {
  return (
    <Panel title={t(TITLES[id])}>
      {/* These pages are written only in English, whatever language the game is in. */}
      <div lang="en-GB" className="policy">
        {id === 'changelog' ? (
          <Markdown text={changelog} />
        ) : (
          <>
            {(policies[id] as Section[]).map((s) => (
              <section key={s.heading}>
                <h3>{s.heading}</h3>
                {s.text?.map((p) => (
                  <p key={p}>{inline(p)}</p>
                ))}
                {s.list && (
                  <ul>
                    {s.list.map((l) => (
                      <li key={l}>{l}</li>
                    ))}
                  </ul>
                )}
              </section>
            ))}
            <p>
              <small>Last updated: {policies.updated}</small>
            </p>
          </>
        )}
      </div>
      <div className="row">
        <Button kind="main" onClick={() => openPanel(null)}>
          {t('close')}
        </Button>
      </div>
    </Panel>
  );
}
