// Features talk to each other only through these messages (docs/GAME.md, 7절).
export function createEvents() {
  const table = new Map();
  return {
    on(name, fn) { if (!table.has(name)) table.set(name, new Set()); table.get(name).add(fn); return () => table.get(name)?.delete(fn); },
    emit(name, data) { for (const fn of [...(table.get(name) || [])]) try { fn(data); } catch (e) { console.error(`이벤트 ${name}`, e); } },
    clear() { table.clear(); },
  };
}
