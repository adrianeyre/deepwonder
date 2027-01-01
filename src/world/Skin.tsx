import { useEffect, useMemo, useState } from 'react';
import * as THREE from 'three';
import { useScene } from './Stage';
import { loadModel, type Part } from './models';
import { sea, wet } from './wet';

export const SKINS = ['plain', 'zebra', 'mottle', 'eyes', 'cloud'] as const;
export type Skin = (typeof SKINS)[number];
const SECONDS = 1.6;

/** A cuttlefish whose skin fades from one pattern to the next. Each change takes over a second, so nothing flashes. */
export function Cuttlefish({
  skin,
  x = 0,
  y,
  size = 1,
}: {
  skin: Skin;
  x?: number;
  y: number;
  size?: number;
}) {
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel('cuttlefish', 0).then((p) => live && setParts(p));
    return () => {
      live = false;
    };
  }, []);
  const show = useMemo(() => ({ uFrom: { value: 0 }, uTo: { value: 0 }, uMix: { value: 1 } }), []);
  const group = useMemo(() => {
    const g = new THREE.Group();
    for (const p of parts) {
      const m = wet(p.material.clone());
      // The water comes first, then this adds to it.
      const water = m.onBeforeCompile.bind(m);
      m.onBeforeCompile = (s, r) => {
        water(s, r);
        Object.assign(s.uniforms, show, { uBeat: sea.uTime });
        s.vertexShader =
          'varying vec3 vSkin;\n' +
          s.vertexShader.replace(
            '#include <begin_vertex>',
            '#include <begin_vertex>\nvSkin = position; float fr = smoothstep(0.12, 0.2, abs(position.x)) * step(-0.12, position.z); transformed.y += sin(uTime * 2.4 + position.z * 26.0) * fr * 0.016;',
          );
        s.fragmentShader =
          `varying vec3 vSkin; uniform float uFrom, uTo, uMix, uBeat;
          float cell(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
          float blot(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(cell(i), cell(i + vec2(1, 0)), f.x), mix(cell(i + vec2(0, 1)), cell(i + vec2(1, 1)), f.x), f.y); }
          vec3 skin(float n, vec3 p) {
            vec3 pale = vec3(0.82, 0.77, 0.66), dark = vec3(0.13, 0.085, 0.065);
            float grain = 0.9 + 0.2 * blot(p.xz * 90.0);
            if (n < 0.5) return vec3(0.23, 0.18, 0.15) * grain;
            if (n < 1.5) { float w = sin(p.z * 62.0 + sin(p.x * 26.0) * 0.9 + blot(p.xz * 14.0) * 2.2); return mix(pale, dark, smoothstep(-0.25, 0.25, w)) * grain; }
            if (n < 2.5) { float b = blot(p.xz * 34.0) * 0.6 + blot(p.xz * 75.0) * 0.4; return mix(vec3(0.2, 0.15, 0.11), vec3(0.72, 0.64, 0.5), smoothstep(0.32, 0.66, b)) * grain; }
            if (n < 3.5) { float d = distance(vec2(abs(p.x), p.z), vec2(0.075, 0.08)); return mix(dark * 0.7, pale * 1.05, smoothstep(0.036, 0.048, d)) * grain; }
            float band = smoothstep(0.0, 1.0, 0.5 + 0.5 * sin(p.z * 15.0 + uBeat * 1.3)); return mix(vec3(0.24, 0.17, 0.13), vec3(0.62, 0.53, 0.41), band) * grain;
          }\n` +
          s.fragmentShader.replace(
            '#include <map_fragment>',
            `#include <map_fragment>
            { float back = smoothstep(-0.05, 0.01, vSkin.y); vec3 s = mix(skin(uFrom, vSkin), skin(uTo, vSkin), smoothstep(0.0, 1.0, uMix)); float eye = smoothstep(0.03, 0.045, distance(vec2(abs(vSkin.x), vSkin.z), vec2(0.1, -0.2))); diffuseColor.rgb = mix(diffuseColor.rgb, s, back * 0.92 * mix(0.35, 1.0, eye)); }`,
          );
      };
      m.customProgramCacheKey = () => 'cuttlefish-skin';
      g.add(new THREE.Mesh(p.geometry, m));
    }
    return g;
  }, [parts, show]);
  useScene((c, dt) => {
    const want = SKINS.indexOf(skin);
    if (show.uTo.value !== want && show.uMix.value >= 1) {
      show.uFrom.value = show.uTo.value;
      show.uTo.value = want;
      show.uMix.value = 0;
    }
    show.uMix.value = Math.min(1, show.uMix.value + dt / SECONDS);
    group.scale.setScalar(size);
    group.position.set(x, y + Math.sin(c.s * 0.8) * 0.02, 0);
    group.rotation.y = 0.55 + Math.sin(c.s * 0.25) * 0.12;
  });
  return <primitive object={group} />;
}
