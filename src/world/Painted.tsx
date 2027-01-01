import { useEffect, useMemo, useState } from 'react';
import * as THREE from 'three';
import { loadModel, type Part } from './models';
import { wet } from './wet';

/** The Submarine in the Player's own paint. Only the yellow hull changes: glass, metal and lamps stay as they are. */
export function PaintedSubmarine({
  paint,
  scale,
  under = false,
}: {
  paint: string;
  scale: number;
  /** Seen under water, with the haze and colours of the sea. */
  under?: boolean;
}) {
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel('submarine', 0)
      .then((p) => live && setParts(p))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);
  const colour = useMemo(() => ({ value: new THREE.Color(paint) }), [paint]);
  const mats = useMemo(
    () =>
      parts.map((p) => {
        const m = p.material.clone();
        if (under) wet(m);
        const sea = under ? m.onBeforeCompile.bind(m) : null;
        m.onBeforeCompile = (s, r) => {
          sea?.(s, r);
          s.uniforms.uPaint = colour;
          s.fragmentShader =
            'uniform vec3 uPaint;\n' +
            s.fragmentShader.replace(
              '#include <map_fragment>',
              `#include <map_fragment>
              { float hull = smoothstep(0.12, 0.34, diffuseColor.r - diffuseColor.b); float shade = max(diffuseColor.r, diffuseColor.g); diffuseColor.rgb = mix(diffuseColor.rgb, uPaint * min(1.15, shade * 1.25), hull); }`,
            );
        };
        m.customProgramCacheKey = () => `painted-${paint}-${under}`;
        return m;
      }),
    [parts, colour, paint, under],
  );
  return (
    <group scale={scale}>
      {parts.map((p, i) => (
        <mesh key={i} geometry={p.geometry} material={mats[i]} />
      ))}
    </group>
  );
}
