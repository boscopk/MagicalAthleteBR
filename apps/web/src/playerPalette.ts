/**
 * Player colours, modelled on the six coloured dice in the Magical Athlete
 * box: each die has a solid body colour and numerals printed in a contrasting
 * ink. A player's colour is their die, their seat chip and their racer ring.
 */
export interface PlayerColor {
  key: "yellow" | "orange" | "lilac" | "white" | "pink" | "sky";
  /** Die body / chip colour. */
  body: string;
  /** Numeral ink on the die. */
  ink: string;
}

export const PLAYER_COLORS: readonly PlayerColor[] = [
  { key: "yellow", body: "#f6c623", ink: "#e2412b" },
  { key: "orange", body: "#f27a2b", ink: "#6c3fa6" },
  { key: "lilac", body: "#b49be2", ink: "#2e6fd4" },
  { key: "white", body: "#f5f2ea", ink: "#7d47b8" },
  { key: "pink", body: "#f28bbf", ink: "#2e6fd4" },
  { key: "sky", body: "#8fd0ef", ink: "#2f9a4a" },
];

function hashSeed(seed: string): number {
  let hash = 2166136261;
  for (let index = 0; index < seed.length; index += 1) {
    hash ^= seed.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

/**
 * Deals the dice out at random, the same way on every client: the shuffle is
 * seeded by the room code, and seat order picks from the shuffled box.
 */
export function playerColors(seed: string, count: number): PlayerColor[] {
  const order = [...PLAYER_COLORS];
  let state = hashSeed(seed || "magical-athlete") || 1;
  for (let index = order.length - 1; index > 0; index -= 1) {
    state = Math.imul(state ^ (state >>> 15), 2246822507) >>> 0;
    state = Math.imul(state ^ (state >>> 13), 3266489909) >>> 0;
    const pick = state % (index + 1);
    [order[index], order[pick]] = [order[pick], order[index]];
  }
  return Array.from({ length: count }, (_, index) => order[index % order.length]);
}
