import { CREATURES, site, t, type Text } from '../content';
import { startCourse } from '../game/session';
import { depthRating } from '../game/progress';
import { openPanel, useGame, useProfile } from '../game/store';
import type { Course } from '../game/quest';
import type { ActivityProps } from './index';
import { Button, Facts, Icon, Pic, ReadButton, Say, type Note } from './kit';

export interface DiveActivity {
  courses: Course[];
  notes: Note[];
  /** A short warning or label, shown before anything else. */
  first?: Text;
}

/** The page for an activity that takes place on a Dive: what it is, what is known, and where to start. */
export function Courses({ data, children }: { data: DiveActivity; children?: React.ReactNode }) {
  const p = useProfile();
  const calm = useGame((s) => s.settings.calm);
  if (!p) return null;
  const made = Object.values(p.made).flatMap((m) =>
    m && typeof m === 'object' && Array.isArray((m as { done?: unknown }).done)
      ? (m as { done: string[] }).done
      : [],
  );
  const list = data.courses.filter((c) => (calm ? c.calm !== 'never' : c.calm !== 'only'));
  return (
    <div>
      {data.first && (
        <p className="label">
          <Say text={data.first} />
        </p>
      )}
      <ul className="courses">
        {list.map((c) => {
          const open = depthRating(p) >= (c.needs ?? 0);
          const face = c.animal ?? c.steps.find((s) => s.creature)?.creature;
          return (
            <li key={c.id} className="card">
              {face && CREATURES.some((x) => x.id === face) && <Pic id={face} size={150} alt="" />}
              <div>
                <h3>
                  {made.includes(c.id) && <Icon name="tick" size={18} />} <Say text={c.name} />
                </h3>
                <p>
                  <Say text={c.about} /> <ReadButton small text={c.about} />
                </p>
                <small>{site(c.site).name}</small>
                {open ? (
                  <Button
                    kind="main"
                    icon="down"
                    onClick={() => {
                      const id = useGame.getState().panelArg?.split(':')[0] ?? '';
                      openPanel(null);
                      startCourse(id, c);
                    }}
                  >
                    {t('startDive')}
                  </Button>
                ) : (
                  <p className="note">{t('needsDeep', { metres: (c.needs ?? 0).toLocaleString() })}</p>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      {children}
      {data.notes.length > 0 && (
        <>
          <h3>{t('whatWeKnow')}</h3>
          <Facts notes={data.notes} />
        </>
      )}
    </div>
  );
}
const Plain = ({ data }: ActivityProps) => <Courses data={data} />;
export default Plain;
