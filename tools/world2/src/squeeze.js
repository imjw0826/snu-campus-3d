// 잃는 것 없이 줄이는 규칙. 묶는 쪽(pack.mjs)과 푸는 쪽(world.js)이 같은 함수를 쓴다. enc면 값 → 차이, 아니면 차이 → 값
export const planes = D => { const n = D.length, b = new Uint8Array(n * 2); for (let i = 0; i < n; i++) { const v = D[i] << 16 >> 16, z = v << 1 ^ v >> 15; b[i] = z; b[n + i] = z >> 8; } return b; };
export const unplanes = (b, n) => { const D = new Int16Array(n); for (let i = 0; i < n; i++) { const z = b[i] | b[n + i] << 8; D[i] = z >>> 1 ^ -(z & 1); } return D; };
// 걷기 격자의 띠: 바로 앞줄 띠의 시작과 끝에서 얼마나 어긋났는지만 적는다. R = 줄·시작·길이
export function runs(R, D, m, enc) {
  let a0 = 0, a1 = 0, p = 0, q = 0, last = 0;
  for (let a = 0; a < m; a++) {
    const pk = a ? R[a - 1] : 0; if (enc) D[a] = R[a] - pk; else R[a] = pk + D[a];
    if (!a || R[a] !== pk) { a0 = a && R[a] === pk + 1 ? a1 : a; a1 = a; p = q = a0; last = 0; }
    while (p < a1 && R[m + p] < last) p++; const s = p < a1 ? R[m + p] : last; if (enc) D[m + a] = R[m + a] - s; else R[m + a] = s + D[m + a]; const at = R[m + a];
    while (q < a1 && R[m + q] + R[2 * m + q] <= at) q++; const e = q < a1 ? R[m + q] + R[2 * m + q] - at : 0; if (enc) D[2 * m + a] = R[2 * m + a] - e; else R[2 * m + a] = e + D[2 * m + a]; last = at + R[2 * m + a];
  }
}
// 칸 높이: 앞줄 같은 칸, 없으면 왼쪽 칸과의 차이
export function heights(R, m, C, h, D, enc) {
  const at = new Uint32Array(C.length + 1), first = new Uint32Array(m); for (let i = 0; i < C.length; i++) at[i + 1] = at[i] + C[i]; for (let a = 0, s = 0; a < m; a++) { first[a] = s; s += R[2 * m + a]; }
  let a1 = 0, p = 0, last = 0;
  for (let a = 0; a < m; a++) { if (!a || R[a] !== R[a - 1]) { p = a && R[a] === R[a - 1] + 1 ? a1 : a; a1 = a; }
    for (let n = 0; n < R[2 * m + a]; n++) { const i = R[m + a] + n, c = first[a] + n; if (!C[c]) continue; while (p < a1 && R[m + p] + R[2 * m + p] <= i) p++;
      const u = p < a1 && R[m + p] <= i ? first[p] + i - R[m + p] : -1; let v = u >= 0 && C[u] ? h[at[u]] : last; for (let q = at[c]; q < at[c + 1]; q++) { if (enc) D[q] = h[q] - v; else h[q] = v + D[q]; v = h[q]; } last = h[at[c]]; } }
  return [first, at];
}
// 나무: 가까운 것끼리 늘어놓으면 차이가 작다. 풀고 나서 같은 씨앗으로 다시 섞는다(멀리서 앞쪽 일부만 그리므로 순서가 고르게 섞여 있어야 한다)
export function mix(u, a, b, seed) { let s = seed; for (let i = b - 1; i > a; i--) { s = Math.imul(s ^ s >>> 15, 0x2c1b3c6d) + 0x9e3779b9 | 0; const j = a + (s >>> 0) % (i - a + 1); for (let k = 0; k < 4; k++) { const t = u[i * 4 + k]; u[i * 4 + k] = u[j * 4 + k]; u[j * 4 + k] = t; } } }
