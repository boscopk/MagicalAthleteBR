import type { World } from "@dimforge/rapier3d-compat";
import { Quaternion, Vector3 } from "three";
import { DICE_FACE_NORMALS } from "../../diceOrientation";

type Rapier = typeof import("@dimforge/rapier3d-compat/exports");
type Vec = { x: number; y: number; z: number };

/** Physical properties shared by the real die and its forecast twin. */
export const DIE_PHYSICS = {
  halfSize: 0.51,
  restitution: 0.5,
  friction: 0.6,
  linearDamping: 0.06,
  angularDamping: 0.2,
  solverIterations: 8,
} as const;

/**
 * Rolls the throw ahead of time on an exact copy of the live physics world (a
 * Rapier snapshot taken right after launch, pieces and all) and returns the
 * rotation the die comes to rest in. The live die then follows the same steps,
 * so it lands the same way unless something moves on the table mid-roll.
 */
export function forecastRestRotation(rapier: Rapier, live: World, dieHandle: number): Quaternion | null {
  let world: World | null = null;
  try {
    world = rapier.World.restoreSnapshot(live.takeSnapshot());
    const die = world.getRigidBody(dieHandle);
    if (!die) return null;
    const maxSteps = Math.ceil(8 / world.timestep);
    let still = 0;
    for (let step = 0; step < maxSteps; step += 1) {
      world.step();
      if (die.isSleeping() || isAtRest(die.linvel(), die.angvel())) still += 1;
      else still = 0;
      if (still >= 12) break;
    }
    const rotation = die.rotation();
    return new Quaternion(rotation.x, rotation.y, rotation.z, rotation.w);
  } catch {
    return null;
  } finally {
    world?.free();
  }
}

export function isAtRest(linvel: Vec, angvel: Vec): boolean {
  return Math.hypot(linvel.x, linvel.y, linvel.z) < 0.05 && Math.hypot(angvel.x, angvel.y, angvel.z) < 0.08;
}

/** Which face (as printed with an identity layout) points up for this die rotation. */
export function topFace(rotation: Quaternion): number {
  let best = 1;
  let bestY = -Infinity;
  for (let value = 1; value <= 6; value += 1) {
    const y = DICE_FACE_NORMALS[value].clone().applyQuaternion(rotation).y;
    if (y > bestY) {
      bestY = y;
      best = value;
    }
  }
  return best;
}

const AXES = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];

/**
 * A rotation of the printed numerals (one of the die's 24 symmetries) that puts
 * `value` on the face that ends up on top, picking the spin around that face that
 * reads most upright from the camera (world -z is "up" on screen).
 */
export function numeralLayout(value: number, rest: Quaternion, numeralUp: (value: number) => Vector3): Quaternion {
  const from = DICE_FACE_NORMALS[value].clone();
  const to = DICE_FACE_NORMALS[topFace(rest)].clone();
  const base = new Quaternion();
  if (from.dot(to) < -0.5) {
    // Opposite faces: half a turn around any axis lying in the face.
    const axis = AXES.find((candidate) => Math.abs(candidate.dot(from)) < 0.5)!;
    base.setFromAxisAngle(axis, Math.PI);
  } else {
    base.setFromUnitVectors(from, to);
  }
  let best = base;
  let bestScore = -Infinity;
  for (let quarter = 0; quarter < 4; quarter += 1) {
    const candidate = new Quaternion().setFromAxisAngle(to, (quarter * Math.PI) / 2).multiply(base);
    const up = numeralUp(value).applyQuaternion(candidate).applyQuaternion(rest);
    const score = -up.z;
    if (score > bestScore) {
      bestScore = score;
      best = candidate;
    }
  }
  return best;
}

/** The smallest turn that brings `value` (under `layout`) to the top from `current`. */
export function nearestRestingRotation(value: number, layout: Quaternion, current: Quaternion): Quaternion {
  const normal = DICE_FACE_NORMALS[value].clone().applyQuaternion(layout).applyQuaternion(current);
  return new Quaternion().setFromUnitVectors(normal.normalize(), new Vector3(0, 1, 0)).multiply(current);
}
