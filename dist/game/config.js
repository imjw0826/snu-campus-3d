// The one place for the game's name, its words and the features it switches on.
export const NAME = '관악 오픈월드';
// Each entry is a folder under dist/features/ whose index.js exports create<Name>(ctx).
export const FEATURES = ['vehicles', 'map', 'missions', 'animals'];
export const PACE = { walk: 2.2, run: 6.2 };
export const CREDITS = [
  ['지도', 'OpenStreetMap contributors', 'ODbL', 'https://www.openstreetmap.org/copyright'],
  ['건물 윤곽 보강', 'Overture Maps', 'ODbL', 'https://overturemaps.org'],
  ['지형', 'AWS Terrain Tiles', '공개 자료', 'https://registry.opendata.aws/terrain-tiles/'],
  ['재질·하늘', 'Poly Haven', 'CC0', 'https://polyhaven.com'],
  ['사람 몸과 걷기 동작', 'Microsoft Rocketbox', 'MIT', 'https://github.com/microsoft/Microsoft-Rocketbox'],
  ['3D 엔진', 'three.js', 'MIT', 'https://threejs.org'],
];
