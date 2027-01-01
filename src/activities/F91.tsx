import { creature, t } from '../content';
import { useProfile } from '../game/store';
import type { ActivityProps } from './index';
import { Courses, type DiveActivity } from './dives';

interface Survey {
  at: number;
  mine: Record<string, number>;
  real: Record<string, number>;
}
/** The survey, with every result so far beside the count that the game kept. */
export default function F91({ data }: ActivityProps) {
  const d = data as DiveActivity;
  const raw = (useProfile()?.made.F91 as { surveys?: Survey[] } | undefined)?.surveys;
  const list = (Array.isArray(raw) ? raw : []).filter((s) => s && s.mine && s.real);
  const kinds = d.courses[0].only ?? [];
  return (
    <Courses data={d}>
      {list.length > 0 && (
        <section>
          <h3>{t('yourSurveys')}</h3>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">{t('date')}</th>
                  {kinds.map((k) => (
                    <th key={k} scope="col">
                      {creature(k).name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {list.map((s) => (
                  <tr key={s.at}>
                    <th scope="row">{new Date(s.at).toLocaleDateString()}</th>
                    {kinds.map((k) => (
                      <td key={k}>{t('mineAndReal', { mine: s.mine[k] ?? 0, real: s.real[k] ?? 0 })}</td>
                    ))}
                  </tr>
                ))}
                {list.length > 1 && (
                  <tr>
                    <th scope="row">{t('sinceLast')}</th>
                    {kinds.map((k) => {
                      const [a, b] = list.slice(-2).map((s) => s.real[k] ?? 0);
                      return <td key={k}>{b > a ? `+${b - a}` : b < a ? `−${a - b}` : '0'}</td>;
                    })}
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <p>{t('surveyNote')}</p>
        </section>
      )}
    </Courses>
  );
}
