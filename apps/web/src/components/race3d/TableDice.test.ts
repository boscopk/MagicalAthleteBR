import { describe, expect, it } from "vitest";
import { inwardThrowVelocity, isInwardDiceDrag } from "./TableDice";

describe("table dice drag", () => {
  it("accepts a deliberate drag toward the board interior", () => {
    expect(isInwardDiceDrag({ z: 3.2 }, { z: 2.4 })).toBe(true);
    expect(inwardThrowVelocity({ x: 0, z: 3.2 }, { x: 0.7, z: 2.4 })).toMatchObject({
      x: 1.75,
    });
    expect(inwardThrowVelocity({ x: 0, z: 3.2 }, { x: 0.7, z: 2.4 }).z).toBeLessThan(0);
  });

  it("rejects taps and outward drags", () => {
    expect(isInwardDiceDrag({ z: 3.2 }, { z: 3.1 })).toBe(false);
    expect(isInwardDiceDrag({ z: 3.2 }, { z: 3.6 })).toBe(false);
  });

  it("clamps extreme sideways launch velocity", () => {
    expect(inwardThrowVelocity({ x: 0, z: 3.2 }, { x: 20, z: -2 }).x).toBe(5.5);
    expect(inwardThrowVelocity({ x: 0, z: 3.2 }, { x: -20, z: -2 }).x).toBe(-5.5);
  });
});

describe("numeralRotation", () => {
  it("stands every settled numeral upright for the camera", async () => {
    const { numeralRotation } = await import("./TableDice");
    const { DICE_FACE_NORMALS, targetQuaternion } = await import("../../diceOrientation");
    const { Vector3 } = await import("three");
    for (const value of [1, 2, 3, 4, 5, 6]) {
      const settled = targetQuaternion(value);
      const facing = new Vector3(0, 0, 1).applyQuaternion(numeralRotation(value)).applyQuaternion(settled);
      const up = new Vector3(0, 1, 0).applyQuaternion(numeralRotation(value)).applyQuaternion(settled);
      expect(facing.y).toBeCloseTo(1);
      expect(up.z).toBeCloseTo(-1);
      expect(new Vector3(0, 0, 1).applyQuaternion(numeralRotation(value)).dot(DICE_FACE_NORMALS[value])).toBeCloseTo(1);
    }
  });
});
