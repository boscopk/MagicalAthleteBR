import { describe, expect, it } from "vitest";
import { PLAYER_COLORS, playerColors } from "./playerPalette";

describe("playerColors", () => {
  it("deals the same dice to every client in a room", () => {
    expect(playerColors("ABCD", 5)).toEqual(playerColors("ABCD", 5));
  });

  it("gives every seat a different die", () => {
    const keys = playerColors("ABCD", 6).map((color) => color.key);
    expect(new Set(keys).size).toBe(6);
    expect(keys.every((key) => PLAYER_COLORS.some((color) => color.key === key))).toBe(true);
  });

  it("shuffles the box differently from room to room", () => {
    const rooms = ["ABCD", "QANT", "CPXD", "KTJD", "LVZU", "NHQL"];
    const firstSeats = new Set(rooms.map((room) => playerColors(room, 1)[0].key));
    expect(firstSeats.size).toBeGreaterThan(1);
  });
});
