// Kodi's settings conditions, with setting ids in place of offsets: terms joined by "+" (and) or "|" (or),
// each "true", "false" or [!]eq|gt|lt(id,value). Kodi does not mix "+" and "|" in one condition.
export const evaluate = (condition: string | undefined, values: Record<string, string>): boolean => {
  if (!condition) return true;
  const term = (s: string) => {
    if (s === 'true' || s === 'false') return s === 'true';
    const m = /^(!?)(eq|gt|lt)\(([^,]+),(.*)\)$/.exec(s.trim());
    if (!m) return true;
    const [, not, op, id, want] = m;
    const value = values[id] ?? '';
    const result =
      op === 'eq' ? value.toLowerCase() === want.toLowerCase() : op === 'gt' ? Number(value) > Number(want) : Number(value) < Number(want);
    return not ? !result : result;
  };
  return condition.includes('+') ? condition.split('+').every(term) : condition.split('|').some(term);
};
