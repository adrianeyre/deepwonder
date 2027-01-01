// Draws the icon at every size that browsers, phones and tablets ask for. Run it after changing the picture.
import { mkdirSync, writeFileSync } from 'node:fs';
import sharp from 'sharp';

/** A clownfish seen through a brass porthole. `small` leaves out what cannot be seen at 32 pixels. */
function picture({ small = false, shape = 'round', scale = 1 } = {}) {
  const corner = shape === 'round' ? 230 : 0;
  const bolts = Array.from({ length: 12 }, (_, i) => {
    const a = ((i * 30 + 15) * Math.PI) / 180;
    const x = 512 + Math.cos(a) * 392;
    const y = 512 + Math.sin(a) * 392;
    return `<circle cx="${x.toFixed(1)}" cy="${(y + 3).toFixed(1)}" r="19" fill="#7a4a0c" opacity=".55"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="17" fill="url(#bolt)"/>`;
  }).join('');
  const ring = small ? 404 : 392;
  const wide = small ? 84 : 92;
  const hole = ring - wide / 2;
  const fish = small ? 'translate(512 520) scale(1.3)' : 'translate(470 526) scale(1.0)';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
<defs>
<linearGradient id="back" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d5a74"/><stop offset="1" stop-color="#04202c"/></linearGradient>
<radialGradient id="sea" cx=".5" cy=".06" r="1.02"><stop offset="0" stop-color="#7fe6ee"/><stop offset=".32" stop-color="#1fa3c4"/><stop offset=".7" stop-color="#0a5b7e"/><stop offset="1" stop-color="#052f48"/></radialGradient>
<linearGradient id="brass" x1=".15" y1="0" x2=".85" y2="1"><stop offset="0" stop-color="#fff0b8"/><stop offset=".22" stop-color="#f6c445"/><stop offset=".55" stop-color="#c98516"/><stop offset=".8" stop-color="#f0b93a"/><stop offset="1" stop-color="#8d560c"/></linearGradient>
<linearGradient id="lip" x1=".15" y1="0" x2=".85" y2="1"><stop offset="0" stop-color="#8d560c"/><stop offset=".5" stop-color="#f9d774"/><stop offset="1" stop-color="#fff3c9"/></linearGradient>
<radialGradient id="bolt" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#fff6d6"/><stop offset=".5" stop-color="#e0a52c"/><stop offset="1" stop-color="#8d560c"/></radialGradient>
<linearGradient id="skin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff9a2e"/><stop offset=".55" stop-color="#f96a12"/><stop offset="1" stop-color="#cf4306"/></linearGradient>
<linearGradient id="white" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#d3e6ee"/></linearGradient>
<linearGradient id="ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e8ffff" stop-opacity=".5"/><stop offset="1" stop-color="#e8ffff" stop-opacity="0"/></linearGradient>
<radialGradient id="bubble" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#ffffff" stop-opacity=".95"/><stop offset=".35" stop-color="#c9f5ff" stop-opacity=".45"/><stop offset="1" stop-color="#e9fdff" stop-opacity=".85"/></radialGradient>
<clipPath id="hole"><circle cx="512" cy="512" r="${hole}"/></clipPath>
<clipPath id="body"><path d="M-236 -6C-214 -92 -112 -150 0 -150C104 -150 176 -96 214 -30C228 -8 228 12 214 32C176 96 104 142 0 142C-112 142 -214 78 -236 -6Z"/></clipPath>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="12"/></filter>
</defs>
<rect width="1024" height="1024" rx="${corner}" fill="url(#back)"/>
<g transform="translate(512 512) scale(${scale}) translate(-512 -512)">
${small ? '' : `<circle cx="512" cy="530" r="${ring + wide / 2}" fill="#021018" opacity=".55" filter="url(#soft)"/>`}
<circle cx="512" cy="512" r="${hole}" fill="url(#sea)"/>
<g clip-path="url(#hole)">
${
  small
    ? ''
    : `<path d="M380 130L250 900L420 900L450 130Z" fill="url(#ray)"/><path d="M520 130L520 860L690 820L600 130Z" fill="url(#ray)" opacity=".8"/><path d="M660 130L790 700L880 640L720 130Z" fill="url(#ray)" opacity=".7"/>
<path d="M120 800C230 730 300 780 380 770C470 758 520 800 620 780C720 762 800 730 920 790L920 960L120 960Z" fill="#06384f"/>
<g fill="none" stroke-linecap="round"><g stroke="#c2417c" stroke-width="30"><path d="M262 850C258 790 232 764 236 716"/><path d="M262 850C268 780 300 770 304 712"/><path d="M262 830C262 770 266 740 268 690"/></g><g stroke="#f08a5d" stroke-width="26"><path d="M764 850C758 796 730 780 734 736"/><path d="M764 850C772 790 806 776 806 728"/><path d="M764 830C766 780 770 760 770 706"/></g></g>`
}
<g transform="${fish}">
<g stroke="#1b1410" stroke-width="${small ? 0 : 13}" stroke-linejoin="round">
<path d="M190 -26C250 -96 318 -112 340 -92C322 -44 320 44 342 96C314 112 246 88 190 28Z" fill="url(#skin)"/>
<path d="M-96 -132C-64 -206 24 -222 84 -198C98 -176 120 -170 150 -176C176 -150 172 -116 160 -92Z" fill="url(#skin)"/>
<path d="M-20 130C10 190 70 204 104 184C118 158 124 136 120 112Z" fill="url(#skin)"/>
</g>
<path d="M-236 -6C-214 -92 -112 -150 0 -150C104 -150 176 -96 214 -30C228 -8 228 12 214 32C176 96 104 142 0 142C-112 142 -214 78 -236 -6Z" fill="url(#skin)"/>
<g clip-path="url(#body)" stroke="#1b1410" stroke-width="${small ? 18 : 14}">
<path d="M-132 -170C-88 -90 -92 -10 -120 170L-58 170C-34 60 -34 -80 -62 -170Z" fill="url(#white)"/>
<path d="M36 -170C44 -100 82 -40 44 0C84 40 48 100 34 170L98 170C122 80 126 -80 100 -170Z" fill="url(#white)"/>
<path d="M176 -100C190 -40 190 40 176 100L222 100L222 -100Z" fill="url(#white)"/>
</g>
${small ? '' : `<path d="M-206 -46C-160 -112 -70 -134 0 -134C60 -134 110 -118 146 -88C90 -104 50 -108 0 -106C-80 -102 -150 -84 -206 -46Z" fill="#fff" opacity=".38"/><path d="M-216 26C-196 34 -178 34 -162 26" fill="none" stroke="#7d2703" stroke-width="10" stroke-linecap="round"/>`}
<path d="M-26 22C24 4 76 22 84 56C66 96 10 104 -22 74Z" fill="#ff8a25" stroke="#1b1410" stroke-width="${small ? 14 : 12}" stroke-linejoin="round"/>
<circle cx="-168" cy="-28" r="${small ? 34 : 30}" fill="#fff"/><circle cx="-172" cy="-28" r="${small ? 25 : 21}" fill="#120d0a"/><circle cx="-180" cy="-37" r="8" fill="#fff"/>
</g>
<g fill="url(#bubble)" stroke="#fff" stroke-opacity=".75" stroke-width="5"><circle cx="262" cy="372" r="${small ? 46 : 36}"/><circle cx="330" cy="286" r="${small ? 0 : 23}"/><circle cx="286" cy="${small ? 262 : 222}" r="${small ? 0 : 15}"/></g>
${small ? '' : `<circle cx="512" cy="512" r="${hole}" fill="none" stroke="#021824" stroke-width="44" opacity=".34" filter="url(#soft)"/><path d="M226 420C262 300 352 224 470 202C380 262 306 336 268 452Z" fill="#fff" opacity=".13"/>`}
</g>
<circle cx="512" cy="512" r="${ring}" fill="none" stroke="url(#brass)" stroke-width="${wide}"/>
${small ? '' : `<circle cx="512" cy="512" r="${ring - wide / 2 + 7}" fill="none" stroke="url(#lip)" stroke-width="14"/><circle cx="512" cy="512" r="${ring + wide / 2 - 5}" fill="none" stroke="#fff3c9" stroke-opacity=".5" stroke-width="6"/>${bolts}`}
</g>
</svg>`;
}

const png = (svg, size) =>
  sharp(Buffer.from(svg), { density: Math.max(72, (72 * size * 2) / 1024) })
    .resize(size, size)
    .png({ compressionLevel: 9 })
    .toBuffer();

/** One .ico file that holds several PNG pictures. */
function ico(pictures) {
  const head = Buffer.alloc(6 + 16 * pictures.length);
  head.writeUInt16LE(1, 2);
  head.writeUInt16LE(pictures.length, 4);
  let at = head.length;
  pictures.forEach(({ size, data }, i) => {
    const o = 6 + i * 16;
    head.writeUInt8(size, o);
    head.writeUInt8(size, o + 1);
    head.writeUInt16LE(1, o + 4);
    head.writeUInt16LE(32, o + 6);
    head.writeUInt32LE(data.length, o + 8);
    head.writeUInt32LE(at, o + 12);
    at += data.length;
  });
  return Buffer.concat([head, ...pictures.map((p) => p.data)]);
}

mkdirSync('public/icons', { recursive: true });
const full = picture();
// Apple and Android cut their own corners, so those pictures fill the whole square.
const square = picture({ shape: 'square', scale: 0.94 });
// Android may cut a circle out of the middle 80%, so everything that matters stays inside it.
const mask = picture({ shape: 'square', scale: 0.86 });
const tiny = picture({ small: true });
const save = async (name, svg, size) => writeFileSync(`public/${name}`, await png(svg, size));
writeFileSync('public/icon.svg', full.replaceAll('\n', ''));
writeFileSync(
  'public/favicon.ico',
  ico([
    { size: 16, data: await png(tiny, 16) },
    { size: 32, data: await png(tiny, 32) },
    { size: 48, data: await png(full, 48) },
  ]),
);
await save('apple-touch-icon.png', square, 180);
for (const n of [16, 32]) await save(`icons/icon-${n}.png`, tiny, n);
for (const n of [96, 192, 512, 1024]) await save(`icons/icon-${n}.png`, full, n);
for (const n of [192, 512]) await save(`icons/icon-maskable-${n}.png`, mask, n);
console.log('Icons drawn in public/ and public/icons/');
