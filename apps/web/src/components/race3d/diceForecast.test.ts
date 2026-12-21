import { describe, expect, it } from "vitest";
import { Quaternion, Vector3 } from "three";
import { DICE_FACE_NORMALS } from "../../diceOrientation";
import { nearestRestingRotation, numeralLayout, topFace } from "./diceForecast";
import { numeralRotation } from "./TableDice";

const numeralUp = (value: number) => new Vector3(0, 1, 0).applyQuaternion(numeralRotation(value));
const randomRotation = (seed: number) => new Quaternion(
  Math.sin(seed * 1.3), Math.cos(seed * 2.1), Math.sin(seed * 0.7 + 1), Math.cos(seed * 1.9 + 2),
).normalize();

describe("dice forecast layout", () => {
  it("puts every result on the face that lands on top", () => {
    for (let seed = 0; seed < 40; seed += 1) {
      // A resting die: snap a random rotation to whichever face is nearest the top.
      const rough = randomRotation(seed);
      const rest = nearestRestingRotation(topFace(rough), new Quaternion(), rough);
      for (let value = 1; value <= 6; value += 1) {
        const layout = numeralLayout(value, rest, numeralUp);
        const up = DICE_FACE_NORMALS[value].clone().applyQuaternion(layout).applyQuaternion(rest);
        expect(up.y).toBeCloseTo(1, 5);
        // Still a proper die: the layout is one of the cube's symmetries.
        const opposite = DICE_FACE_NORMALS[7 - value].clone().applyQuaternion(layout).applyQuaternion(rest);
        expect(opposite.y).toBeCloseTo(-1, 5);
      }
    }
  });

  it("turns the smallest way to a wanted face", () => {
    const current = new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), 0.3);
    const target = nearestRestingRotation(1, new Quaternion(), current);
    expect(DICE_FACE_NORMALS[1].clone().applyQuaternion(target).y).toBeCloseTo(1, 5);
    expect(current.angleTo(target)).toBeCloseTo(0.3, 5);
  });
});
