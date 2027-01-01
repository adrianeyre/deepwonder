import * as THREE from 'three';
import { sea, wet } from '../wet';
import type { Kind } from './body';

export interface Pictures {
  fabric: THREE.DataArrayTexture;
  skin: THREE.Texture;
  eyes: THREE.Texture;
  brows: THREE.Texture;
  lashes: THREE.Texture;
  hair: THREE.Texture | null;
  patch: THREE.Texture | null;
}

const VERTEX = `
  attribute vec3 aMain;
  attribute vec2 aMore;
  varying vec3 vMain;
  varying vec2 vMore;
  varying vec3 vRest;
  varying vec3 vRestNormal;
  varying mat3 vFrame;
`;
/** The cloth is laid on from three sides in the shape the body was made in, so it bends with the body and has no seams. */
const FRAGMENT = `
  precision highp sampler2DArray;
  uniform sampler2DArray uFabric;
  varying vec3 vMain;
  varying vec2 vMore;
  varying vec3 vRest;
  varying vec3 vRestNormal;
  varying mat3 vFrame;
  vec4 closeUp(float layer, float often) {
    vec3 w = pow(abs(normalize(vRestNormal)), vec3(4.0)); w /= w.x + w.y + w.z;
    vec3 p = vRest * often;
    vec3 a = texture(uFabric, vec3(p.zy, layer)).xyz - 0.5, b = texture(uFabric, vec3(p.xz, layer)).xyz - 0.5, c = texture(uFabric, vec3(p.xy, layer)).xyz - 0.5;
    return vec4(vec3(0.0, a.y, a.x) * w.x + vec3(b.x, 0.0, b.y) * w.y + vec3(c.xy, 0.0) * w.z, a.z * w.x + b.z * w.y + c.z * w.z);
  }
  float edge(float d) { float f = fwidth(d) + 1e-5; return smoothstep(-f, f, d); }
  float pattern(float kind) {
    vec3 n = abs(vRestNormal);
    vec2 p = vec2(n.x > n.z * 1.15 ? vRest.z : vRest.x, vRest.y);
    if (kind < 0.5) return 0.0;
    if (kind < 1.5) return edge(abs(fract(p.y / 0.06) - 0.5) - 0.27);
    if (kind < 2.5) return edge(abs(fract((p.y + 0.008 * sin(p.x * 120.0)) / 0.052) - 0.5) - 0.3);
    if (kind < 3.5) { vec2 q = p / 0.048; q.x += 0.5 * mod(floor(q.y), 2.0); return edge(0.27 - length(fract(q) - 0.5)); }
    vec2 q = p / vec2(0.036, 0.024); float r = floor(q.y); float d = 1.0;
    for (int i = 0; i < 2; i++) { float j = r + float(i); vec2 c = vec2(fract(q.x + 0.5 * mod(j, 2.0)) - 0.5, q.y - j); d = min(d, abs(length(c * vec2(1.0, 0.55)) - 0.5)); }
    return edge(0.055 - d);
  }
  vec4 cloth;
`;

/** Adds the Avatar's own steps to a material, after the ones for being under water. */
function extend(m: THREE.MeshStandardMaterial, kind: Kind, p: Pictures, under: boolean) {
  if (under) wet(m);
  const before = under ? m.onBeforeCompile.bind(m) : null;
  const solid = kind === 'solid';
  const skin = kind === 'skin';
  m.onBeforeCompile = (s, r) => {
    before?.(s, r);
    s.uniforms.uFabric = { value: p.fabric };
    s.vertexShader =
      VERTEX +
      (solid
        ? 'attribute vec3 aAccent;\nattribute vec4 aSurface;\nvarying vec3 vAccent;\nvarying vec4 vSurface;\n'
        : '') +
      s.vertexShader.replace(
        '#include <skinnormal_vertex>',
        `#include <skinnormal_vertex>
        vMain = aMain; vMore = aMore; vRest = position; vRestNormal = normal;
        ${solid ? 'vAccent = aAccent; vSurface = aSurface;' : ''}
        vFrame = normalMatrix * mat3(skinMatrix);`,
      );
    s.fragmentShader =
      FRAGMENT +
      (solid ? 'varying vec3 vAccent;\nvarying vec4 vSurface;\n' : '') +
      s.fragmentShader
        .replace(
          '#include <map_fragment>',
          `if (vMore.y < 0.0) discard;
          #include <map_fragment>`,
        )
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
          ${
            solid
              ? `cloth = closeUp(vSurface.x, vSurface.y);
                float soft = smoothstep(0.3, 0.7, vSurface.z);
                cloth *= mix(0.25, 1.0, soft);
                diffuseColor.rgb = mix(vMain, vAccent, vMore.x < 8.5 ? pattern(vMore.x) : 0.0) * (1.0 + 0.5 * cloth.w);`
              : skin
                ? `cloth = closeUp(11.0, 22.0) * 0.6; diffuseColor.rgb *= vMain / 0.62 * (1.0 - 0.4 * dot(vMain, vec3(0.33))) * (1.0 + 0.12 * cloth.w);`
                : kind === 'hair' || kind === 'brows' || kind === 'lashes'
                  ? `cloth = vec4(0.0); diffuseColor.rgb *= vMain / 0.4${kind === 'brows' ? ' * 0.8' : ''};`
                  : kind === 'patch' && !p.patch
                    ? 'cloth = closeUp(2.0, 26.0); diffuseColor.rgb = vMain * (1.0 + 0.7 * cloth.w);'
                    : 'cloth = vec4(0.0);'
          }`,
        )
        .replace(
          '#include <roughnessmap_fragment>',
          `#include <roughnessmap_fragment>
          ${solid ? 'roughnessFactor = clamp(vSurface.z - 0.35 * cloth.w, 0.05, 1.0);' : ''}`,
        )
        .replace(
          '#include <metalnessmap_fragment>',
          `#include <metalnessmap_fragment>
          ${solid ? 'metalnessFactor = vSurface.w;' : ''}`,
        )
        .replace(
          '#include <normal_fragment_maps>',
          `#include <normal_fragment_maps>
          normal = normalize(normal + vFrame * cloth.xyz * 1.4);`,
        )
        .replace(
          '#include <emissivemap_fragment>',
          `#include <emissivemap_fragment>
          ${solid ? 'if (vMore.x > 8.5) totalEmissiveRadiance += vMain * 1.6;' : ''}`,
        )
        .replace(
          '#include <lights_fragment_end>',
          `#include <lights_fragment_end>
          ${
            // Light goes a little way into skin, so its shadows are soft and warm.
            skin
              ? 'reflectedLight.indirectDiffuse += diffuseColor.rgb * vec3(0.10, 0.035, 0.02) * pow(1.0 - saturate(dot(normal, geometryViewDir)), 2.0);'
              : ''
          }`,
        );
  };
  m.customProgramCacheKey = () => `avatar-${kind}-${under}-${kind === 'patch' && !!p.patch}`;
  return m;
}

/** One material for each way of drawing. */
export function paintsFor(p: Pictures, under: boolean, env: THREE.Texture): Record<Kind, THREE.Material> {
  const make = (kind: Kind, o: THREE.MeshStandardMaterialParameters) =>
    extend(new THREE.MeshStandardMaterial({ envMap: env, envMapIntensity: 0.3, ...o }), kind, p, under);
  const strands = {
    alphaTest: 0.42,
    alphaToCoverage: true,
    side: THREE.DoubleSide,
    // How see-through a strand is decides which samples it covers. It must not make the canvas itself see-through,
    // or the page behind shows as pale dots.
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.ZeroFactor,
    blendSrcAlpha: THREE.OneFactor,
    blendDstAlpha: THREE.OneFactor,
  } as const;
  return {
    solid: make('solid', { side: THREE.DoubleSide }),
    skin: make('skin', { map: p.skin, roughness: 0.55 }),
    hair: make('hair', { map: p.hair, roughness: 0.55, ...strands }),
    brows: make('brows', { map: p.brows, roughness: 0.8, transparent: true, depthWrite: false }),
    lashes: make('lashes', {
      map: p.lashes,
      roughness: 0.8,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
    }),
    eyes: make('eyes', { map: p.eyes, roughness: 0.12, envMapIntensity: 0.7 }),
    patch: make('patch', { map: p.patch, roughness: 0.85 }),
    glass: make('glass', {
      color: '#dcebf0',
      roughness: 0.04,
      transparent: true,
      opacity: 0.16,
      depthWrite: false,
      side: THREE.DoubleSide,
      envMapIntensity: 1.1,
    }),
  };
}

const skies = new WeakMap<THREE.WebGLRenderer, THREE.Texture>();
/** A soft, plain sky for metal, glass and eyes to reflect. */
export function skyFor(gl: THREE.WebGLRenderer) {
  let t = skies.get(gl);
  if (t) return t;
  const scene = new THREE.Scene();
  const sky = new THREE.Mesh(
    new THREE.SphereGeometry(10, 32, 16),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      vertexShader:
        'varying vec3 d; void main() { d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader:
        'varying vec3 d; void main() { float h = normalize(d).y; vec3 c = mix(vec3(0.16, 0.2, 0.22), vec3(0.86, 0.92, 0.98), smoothstep(-0.25, 0.35, h)); c += vec3(5.0, 4.6, 4.0) * smoothstep(0.9, 0.97, dot(normalize(d), normalize(vec3(0.5, 0.7, 0.5)))); gl_FragColor = vec4(c, 1.0); }',
    }),
  );
  scene.add(sky);
  const maker = new THREE.PMREMGenerator(gl);
  t = maker.fromScene(scene, 0.03).texture;
  maker.dispose();
  sky.geometry.dispose();
  sky.material.dispose();
  skies.set(gl, t);
  return t;
}
/** Under water the reflections fade with the light, so that nothing glows in the dark. */
export const shineNow = () => {
  const c = sea.uWater.value;
  return Math.min(0.3, (c.r + c.g + c.b) * 0.4);
};
