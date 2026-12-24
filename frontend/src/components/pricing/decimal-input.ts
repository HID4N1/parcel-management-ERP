// UI-only decimal parsing for comparing settings and sizing sliders. Pricing stays on the backend.
export function scaledDecimal(value: string, places: number): bigint | null {
  if (!/^(?:\d+)(?:\.\d+)?$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  if (fraction.length > places || whole.length > 10 - places) return null;
  return BigInt(whole) * BigInt(10) ** BigInt(places) + BigInt(fraction.padEnd(places, "0"));
}

export function sameDecimal(left: string, right: string, places: number): boolean {
  const a = scaledDecimal(left, places), b = scaledDecimal(right, places);
  return a !== null && b !== null && a === b;
}
