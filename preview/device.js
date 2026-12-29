// Phones and tablets: browsers there close a page that holds too much memory,
// so they get lighter shadows, textures and distances than a computer.
// Workers load this file too and have no screen to ask.
export const lite = !!globalThis.matchMedia?.('(pointer: coarse)').matches;
// Once a shape or picture is on the GPU its copy in page memory can go.
export function release(geometry) {
  if (!lite) return geometry;
  if (!geometry.boundingSphere) geometry.computeBoundingSphere();
  for (const a of [...Object.values(geometry.attributes), geometry.index]) a?.onUpload(function () { this.array = null; });
  return geometry;
}
export function releaseImage(texture) {
  if (lite) texture.onUpdate = () => { texture.image.width = texture.image.height = 0; texture.onUpdate = null; };
  return texture;
}
