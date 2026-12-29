import { sculpt, paint } from './sculpt.js?v=20261229-a';

// Three neighbours of Gwanak: street cats, magpies and red squirrels, in metres,
// facing +z. Every part is modelled around its own joint.
const near = (x, y, z, c, r) => Math.hypot(x - c[0], y - c[1], z - c[2]) < r;
// Edges of patches wander a little, as fur does.
const wob = (x, y, z, s = 40) => Math.sin(x * s + 1.3) * .5 + Math.sin(y * s * 1.3 + z * s) * .5;

export function* catShapes() {
  yield ['body', sculpt([['ball', [0, .01, -.13], [.075, .085, .11]], ['ball', [0, .012, .02], [.068, .078, .12]], ['ball', [0, .02, .13], [.062, .078, .08]], ['limb', [0, .04, .16], [0, .085, .205], .05, .042], ['ball', [.05, -.03, -.15], [.034, .07, .055]], ['ball', [-.05, -.03, -.15], [.034, .07, .055]]], { melt: .06, detail: 50 })];
  yield ['head', sculpt([['ball', [0, .03, .03], [.062, .055, .058]], ['ball', [0, .012, .077], [.03, .022, .025]], ['ball', [.032, .012, .05], [.028, .026, .03]], ['ball', [-.032, .012, .05], [.028, .026, .03]], ['limb', [.036, .064, .024], [.046, .108, .02], .021, .004], ['limb', [-.036, .064, .024], [-.046, .108, .02], .021, .004]], { melt: .016, detail: 34 })];
  yield ['eye', sculpt([['ball', [0, 0, 0], [.0105, .0125, .006]]], { melt: .001, detail: 9 })];
  yield ['leg', sculpt([['limb', [0, 0, 0], [0, -.1, .004], .028, .018], ['limb', [0, -.1, .004], [0, -.178, 0], .018, .0155], ['ball', [0, -.184, .012], [.019, .012, .027]]], { melt: .018, detail: 26 })];
  yield ['tail', sculpt([['limb', [0, 0, 0], [0, 0, -.11], .0175, .016]], { melt: .01, detail: 16 })];
}
const MILK = '#efe9df', NOSE = '#c98379';
const catCoat = (base, stripe, white, patches) => ({
  body: (x, y, z) => { if (white && (y < -.045 + wob(x, y, z) * .008 || z > .13 && y < .045)) return MILK; if (patches) { const p = patches(x, y, z); if (p) return p; } return stripe && Math.sin(z * 62 + wob(x, y, z, 24) * 1.1) > .45 && y > -.03 ? stripe : base; },
  head: (x, y, z) => { if (y < .021 && z > .095) return Math.abs(x) < .008 && y > .012 ? NOSE : white || patches ? MILK : '#e9dfcd'; if (z > .098 && Math.abs(x) < .0085 && y < .029) return NOSE; if (y > .078 && z > .026 && near(Math.abs(x), y, 0, [.042, .088, 0], .017)) return '#c9968b'; if (white && (y < .03 && z > .02 || Math.abs(x) < .012 + (.05 - y) * .3 && z > .06)) return MILK; if (!white && !patches && y < .018 && z > .05) return '#e9dfcd'; if (patches) return patches(x * 1.4, y, z, true) || MILK; return stripe && y > .045 && Math.sin(Math.abs(x) * 230 + 1) > .35 ? stripe : base; },
  leg: (x, y) => white ? y < -.075 ? MILK : base : patches ? MILK : stripe && Math.sin(y * 120) > .5 ? stripe : base,
  tail: (x, y, z) => patches ? '#33302e' : stripe && Math.sin(z * 110) > .3 ? stripe : base,
});
const calico = (x, y, z) => { const w = wob(x, y, z, 17); if (y < -.03) return MILK; return w > .32 ? '#cf8440' : w < -.28 ? '#33302e' : MILK; };
export const COATS = {
  cheese: { ...catCoat('#d99a55', '#b8722f', true), eyes: '#b98a2e' },
  mackerel: { ...catCoat('#8d8579', '#4a443d', false), eyes: '#8fa04a' },
  tuxedo: { ...catCoat('#2b2b2e', null, true), eyes: '#c4a53a' },
  calico: { ...catCoat(MILK, null, false, calico), eyes: '#9a9a45' },
};
export const dressCat = (shapes, coat) => ({ body: paint(shapes.body, coat.body), head: paint(shapes.head, coat.head), leg: paint(shapes.leg, coat.leg), tail: paint(shapes.tail, coat.tail), eye: paint(shapes.eye, x => Math.abs(x) < .0034 ? '#0d0d0c' : coat.eyes, 0, .0008) });

const INK = '#17181c', SNOW = '#f1f1ec', BLUE = '#24446b', TEAL = '#1d4b46';
export function* magpieShapes() {
  yield ['body', sculpt([['ball', [0, 0, 0], [.058, .058, .088], -.35], ['ball', [0, .035, .055], [.045, .05, .05]], ['ball', [0, -.012, -.07], [.034, .03, .05]], ['ball', [.05, .008, -.022], [.015, .037, .085], -.18], ['ball', [-.05, .008, -.022], [.015, .037, .085], -.18]], { melt: .03, detail: 40 })];
  yield ['head', sculpt([['ball', [0, .022, .012], [.034, .034, .04]], ['limb', [0, .016, .042], [0, .008, .088], .012, .004]], { melt: .012, detail: 28 })];
  yield ['eye', sculpt([['ball', [0, 0, 0], [.0055, .0055, .004]]], { melt: .001, detail: 8 })];
  yield ['wing', sculpt([['ball', [.09, 0, -.01], [.095, .007, .052]], ['ball', [.18, 0, -.03], [.075, .005, .042]]], { melt: .02, detail: 40 })];
  yield ['tail', sculpt([['ball', [0, 0, -.12], [.023, .006, .135]], ['ball', [0, .002, -.07], [.018, .009, .08]]], { melt: .01, detail: 34 })];
  yield ['leg', sculpt([['limb', [0, 0, 0], [0, -.062, .004], .0065, .0042], ['limb', [0, -.062, .002], [0, -.066, .027], .004, .0028], ['limb', [0, -.062, .002], [.012, -.066, .02], .0036, .0026], ['limb', [0, -.062, .002], [-.012, -.066, .02], .0036, .0026]], { melt: .005, detail: 26 })];
}
export const dressMagpie = s => ({
  body: paint(s.body, (x, y, z) => Math.abs(x) > .046 && z > -.045 && z < .052 && y > -.012 && y < .05 ? SNOW : Math.abs(x) > .044 ? BLUE : y < .012 && z > -.075 && z < .075 ? SNOW : INK, .04),
  head: paint(s.head, () => INK, .03), eye: paint(s.eye, () => '#3a2f22', 0, 0),
  wing: paint(s.wing, (x, y, z) => x > .125 && z < .005 ? SNOW : x < .075 && z > -.005 ? SNOW : z < -.03 ? BLUE : INK, .04),
  tail: paint(s.tail, (x, y, z) => z < -.06 ? Math.abs(x) < .009 ? TEAL : BLUE : INK, .04), leg: paint(s.leg, () => '#22211f', 0),
});

export function* squirrelShapes() {
  yield ['body', sculpt([['ball', [0, 0, -.045], [.046, .052, .06]], ['ball', [0, .012, .035], [.036, .04, .055]], ['ball', [.034, -.018, -.045], [.02, .034, .04]], ['ball', [-.034, -.018, -.045], [.02, .034, .04]]], { melt: .03, detail: 30 })];
  yield ['head', sculpt([['ball', [0, .016, .016], [.029, .028, .034]], ['ball', [0, .006, .045], [.013, .012, .015]], ['limb', [.017, .036, .008], [.022, .056, .003], .0062, .0026], ['limb', [-.017, .036, .008], [-.022, .056, .003], .0062, .0026], ['limb', [.022, .056, .003], [.025, .073, -.004], .0024, .0011], ['limb', [-.022, .056, .003], [-.025, .073, -.004], .0024, .0011]], { melt: .01, detail: 38 })];
  yield ['eye', sculpt([['ball', [0, 0, 0], [.0058, .0062, .004]]], { melt: .001, detail: 8 })];
  yield ['leg', sculpt([['limb', [0, 0, 0], [0, -.05, .006], .013, .008], ['ball', [0, -.055, .014], [.008, .006, .018]]], { melt: .008, detail: 20 })];
  yield ['tail', sculpt([['limb', [0, 0, 0], [0, .02, -.055], .014, .026], ['limb', [0, .02, -.055], [0, .09, -.085], .028, .036], ['limb', [0, .09, -.085], [0, .16, -.07], .036, .03], ['limb', [0, .16, -.07], [0, .195, -.1], .028, .01]], { melt: .02, detail: 34 })];
  yield ['nut', sculpt([['ball', [0, 0, 0], [.011, .014, .011]], ['ball', [0, .01, 0], [.0125, .006, .0125]]], { melt: .002, detail: 10 })];
}
export const dressSquirrel = s => ({
  body: paint(s.body, (x, y, z) => y < -.022 + wob(x, y, z) * .004 && Math.abs(x) < .03 || z > .06 && y < .002 && Math.abs(x) < .024 ? '#ece7dc' : '#5b4a40', .14),
  head: paint(s.head, (x, y, z) => y < -.002 && z > .012 && z < .045 ? '#e6dfd3' : z > .055 ? '#2a2320' : y > .05 ? '#2f2824' : '#5f4d42', .12), eye: paint(s.eye, () => '#0c0b0a', 0),
  leg: paint(s.leg, () => '#4d3f37', .1), tail: paint(s.tail, (x, y, z) => wob(x * 3, y * 3, z * 3) > .4 || Math.sin(y * 420 + z * 160) > .75 ? '#75604f' : '#3f342e', .3, .002), nut: paint(s.nut, (x, y) => y > .006 ? '#6d4f2c' : '#b98545', .05),
});
