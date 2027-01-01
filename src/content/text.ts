/** Finds every string that can be read aloud: both levels of every { easy, full } pair. */
export function walkText(node: unknown): string[] {
  if (Array.isArray(node)) return node.flatMap(walkText);
  if (!node || typeof node !== 'object') return [];
  const o = node as Record<string, unknown>;
  if (typeof o.easy === 'string' && typeof o.full === 'string')
    return o.easy === o.full ? [o.easy] : [o.easy, o.full];
  return Object.values(o).flatMap(walkText);
}
