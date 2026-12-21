export type WorldPoint = { x: number; z: number };

export interface TrackPose {
  position: WorldPoint;
  tangent: WorldPoint;
  size: readonly [number, number];
}

export interface RacerPlacementInput {
  athleteId: string;
  playerIndex: number;
  position: number;
  finished: boolean;
  finishPosition: number | null;
  eliminated: boolean;
}

export interface RacerPlacement extends RacerPlacementInput {
  world: WorldPoint;
  slotIndex: number;
  slotCount: number;
  /** Size multiplier for the standee, from how crowded its space is. */
  pieceScale: number;
  tangent: WorldPoint;
}

export const TRACK_LENGTH = 30;

// One print grid shared by the artwork, 2D renderer and 3D racer placement.
export const BOARD_SIZE = { width: 24, depth: 7.2 } as const;
/**
 * Sized against the physical game: a standard wooden racer stands about as
 * tall as a track space is wide (~1.55 world units here) and is a chunky
 * slab a bit over a third as thick as it is wide.
 */
export const RACER_PIECE_DIMENSIONS = {
  baseRadius: 0.32,
  portraitWidth: 0.73,
  portraitHeight: 1.45,
  thickness: 0.27,
} as const;
/**
 * Pieces cut bigger than the rest. Huge Baby is a block as wide as a whole
 * track space and far thicker than any other racer.
 */
export const OVERSIZED_RACERS: Readonly<Record<string, { size: number; thickness: number }>> = {
  huge_baby: { size: 1.3, thickness: 2.6 },
};

export function standeeThickness(athleteId: string, scale = 1): number {
  return RACER_PIECE_DIMENSIONS.thickness * (OVERSIZED_RACERS[athleteId]?.thickness ?? 1) * scale;
}

/** Face size of a racer's standee, keeping the token's printed proportions. */
export function standeeFaceSize(athleteId: string, pixels: { width: number; height: number }, scale = 1) {
  return tokenPlaneSize(pixels, scale * (OVERSIZED_RACERS[athleteId]?.size ?? 1));
}
/**
 * Racer tokens are standee cut-outs that share one pixel scale: a typical
 * racer is ~239 px tall, Legs is taller, Huge Baby is short and wide. Keeping
 * that scale (instead of stretching every token into the same rectangle)
 * preserves each standee's real proportions from the physical game.
 */
export const STANDARD_TOKEN_PIXEL_HEIGHT = 239;
export const DEFAULT_TOKEN_PIXELS = { width: 120, height: STANDARD_TOKEN_PIXEL_HEIGHT } as const;

export function tokenPlaneSize(pixels: { width: number; height: number }, scale = 1) {
  const unit = RACER_PIECE_DIMENSIONS.portraitHeight / STANDARD_TOKEN_PIXEL_HEIGHT;
  const width = Math.max(1, pixels.width) * unit * scale;
  const height = Math.max(1, pixels.height) * unit * scale;
  return { width, height };
}

export const FINISH_BADGE_RECT = { x: 25, y: 128, width: 82, height: 116 } as const;

export const REFERENCE_BOARD = { width: 1200, height: 360 } as const;
export const TRACK_PRINT = { inset: 20, cellWidth: 1160 / 15, cellHeight: 80 } as const;
const WORLD_SCALE = BOARD_SIZE.width / REFERENCE_BOARD.width;
export const TRACK_GRID_GAP = 0.06;
const SLOT_EDGE_CLEARANCE = 0.05;

type ReferenceRect = {
  x: number;
  y: number;
  width: number;
  height: number;
  tangent: WorldPoint;
};

function referenceRectToPose(rect: ReferenceRect): TrackPose {
  return {
    position: {
      x: (rect.x + rect.width / 2 - REFERENCE_BOARD.width / 2) * WORLD_SCALE,
      z: (rect.y + rect.height / 2 - REFERENCE_BOARD.height / 2) * WORLD_SCALE,
    },
    tangent: rect.tangent,
    size: [
      Math.max(0, rect.width * WORLD_SCALE - TRACK_GRID_GAP),
      Math.max(0, rect.height * WORLD_SCALE - TRACK_GRID_GAP),
    ],
  };
}

export function referenceRectForStep(step: number): ReferenceRect {
  const { inset, cellWidth, cellHeight } = TRACK_PRINT;
  if (step === 0) {
    return { x: inset, y: inset, width: cellWidth * 3, height: cellHeight, tangent: { x: 1, z: 0 } };
  }
  if (step <= 12) {
    return {
      x: inset + (step + 2) * cellWidth, y: inset, width: cellWidth, height: cellHeight,
      tangent: { x: 1, z: 0 },
    };
  }
  if (step <= 14) {
    return { x: inset + 14 * cellWidth, y: inset + (step - 12) * cellHeight,
      width: cellWidth, height: cellHeight, tangent: { x: 0, z: 1 } };
  }
  if (step <= 29) {
    return { x: inset + (29 - step) * cellWidth, y: inset + 3 * cellHeight,
      width: cellWidth, height: cellHeight, tangent: { x: -1, z: 0 } };
  }
  return { ...FINISH_BADGE_RECT, tangent: { x: 0, z: -1 } };
}

const TRACK_POSES = Array.from(
  { length: TRACK_LENGTH + 1 },
  (_, step) => referenceRectToPose(referenceRectForStep(step)),
);

const ELIMINATED_POSE: TrackPose = {
  position: { x: 0, z: 3.8 },
  tangent: { x: 1, z: 0 },
  size: [5.6, 0.35],
};

function clampSlotCount(slotCount: number): number {
  return Math.max(1, Math.min(6, Math.round(slotCount)));
}

function slotCoordinate(slotIndex: number, slotCount: number): { along: number; across: number } {
  const index = Math.max(0, Math.min(slotIndex, slotCount - 1));
  const slots = {
    1: [{ along: 0, across: 0 }],
    2: [{ along: -0.5, across: 0 }, { along: 0.5, across: 0 }],
    3: [{ along: -1, across: 0 }, { along: 0, across: 0 }, { along: 1, across: 0 }],
    4: [
      { along: -0.5, across: -0.5 }, { along: 0.5, across: -0.5 },
      { along: -0.5, across: 0.5 }, { along: 0.5, across: 0.5 },
    ],
    5: [
      { along: -1, across: -0.5 }, { along: 0, across: -0.5 }, { along: 1, across: -0.5 },
      { along: -0.5, across: 0.5 }, { along: 0.5, across: 0.5 },
    ],
    6: [
      { along: -1, across: -0.5 }, { along: 0, across: -0.5 }, { along: 1, across: -0.5 },
      { along: -1, across: 0.5 }, { along: 0, across: 0.5 }, { along: 1, across: 0.5 },
    ],
  } as const;
  return slots[slotCount as keyof typeof slots][index];
}

export function racerPieceScale(slotCount: number): number {
  switch (clampSlotCount(slotCount)) {
    case 1: return 1;
    case 2: return 0.82;
    case 3: return 0.64;
    case 4: return 0.57;
    case 5: return 0.52;
    default: return 0.5;
  }
}

function alongLength(pose: TrackPose): number {
  return Math.abs(pose.tangent.x) > 0 ? pose.size[0] : pose.size[1];
}

const STANDARD_CELL_ALONG = TRACK_PRINT.cellWidth * WORLD_SCALE - TRACK_GRID_GAP;

/**
 * Standee scale for a crowd of `slotCount` racers on `pose`. Ordinary spaces
 * shrink pieces as they fill up; the long start box and finish badge have
 * room to keep crowds close to full size.
 */
export function placementScale(pose: TrackPose, slotCount: number): number {
  const roomier = Math.max(1, Math.min(1.9, alongLength(pose) / STANDARD_CELL_ALONG));
  return Math.min(1, racerPieceScale(slotCount) * roomier);
}

export function normalizedTrackStep(position: number, finishLine = TRACK_LENGTH): number {
  const safeFinishLine = Number.isFinite(finishLine) ? Math.max(1, finishLine) : TRACK_LENGTH;
  const safePosition = Number.isFinite(position) ? Math.max(0, Math.min(position, safeFinishLine)) : 0;
  return Math.max(0, Math.min(TRACK_LENGTH, Math.round((safePosition / safeFinishLine) * TRACK_LENGTH)));
}

export function trackPose(position: number, finishLine = TRACK_LENGTH): TrackPose {
  return TRACK_POSES[normalizedTrackStep(position, finishLine)];
}

export function slotWorldPosition(pose: TrackPose, slotIndex: number, slotCount = 6): WorldPoint {
  const count = clampSlotCount(slotCount);
  const coordinate = slotCoordinate(slotIndex, count);
  const scale = placementScale(pose, count);
  const footprint = (RACER_PIECE_DIMENSIONS.portraitWidth * scale) / 2;
  const alongSize = Math.abs(pose.tangent.x) > 0 ? pose.size[0] : pose.size[1];
  const acrossSize = Math.abs(pose.tangent.x) > 0 ? pose.size[1] : pose.size[0];
  const alongMax = count <= 2 ? 0.5 : 1;
  const acrossMax = count <= 3 ? 0 : 0.5;
  const alongStep = Math.max(0, (alongSize - 2 * (footprint + SLOT_EDGE_CLEARANCE)) / (2 * alongMax));
  const acrossStep = acrossMax === 0 ? 0 : Math.max(0, (acrossSize - 2 * (footprint + SLOT_EDGE_CLEARANCE)) / (2 * acrossMax));
  const normal = { x: -pose.tangent.z, z: pose.tangent.x };
  const alongOffset = coordinate.along * alongStep;
  const acrossOffset = coordinate.across * acrossStep;
  return {
    x: pose.position.x + pose.tangent.x * alongOffset + normal.x * acrossOffset,
    z: pose.position.z + pose.tangent.z * alongOffset + normal.z * acrossOffset,
  };
}

/**
 * On the finish space the order matters: the winner stands furthest along the
 * track, the runner-up just behind, and so on. Racers that have not finished
 * (standing on the last space) queue up behind the finishers.
 */
function finishLineSlots(racers: readonly RacerPlacementInput[], slotCount: number): Map<RacerPlacementInput, number> {
  const slots = new Map<RacerPlacementInput, number>();
  if (racers.length === 0) return slots;
  const count = clampSlotCount(slotCount);
  const frontFirst = Array.from({ length: count }, (_, index) => index)
    .sort((a, b) => slotCoordinate(b, count).along - slotCoordinate(a, count).along || a - b);
  const ranked = [...racers].sort((a, b) =>
    Number(b.finished) - Number(a.finished)
    || (a.finishPosition ?? Infinity) - (b.finishPosition ?? Infinity));
  ranked.forEach((racer, rank) => slots.set(racer, frontFirst[rank] ?? rank));
  return slots;
}

export function assignRacerPlacements(racers: readonly RacerPlacementInput[], finishLine = TRACK_LENGTH): RacerPlacement[] {
  const sorted = [...racers].sort((a, b) => a.playerIndex - b.playerIndex || a.athleteId.localeCompare(b.athleteId));
  const candidates = sorted.map((racer) => {
    if (racer.eliminated) return { racer, pose: ELIMINATED_POSE, bucket: "eliminated" };
    const step = racer.finished ? TRACK_LENGTH : normalizedTrackStep(racer.position, finishLine);
    return { racer, pose: TRACK_POSES[step], bucket: `track:${step}` };
  });
  const slotCounts = new Map<string, number>();
  for (const { bucket } of candidates) slotCounts.set(bucket, (slotCounts.get(bucket) ?? 0) + 1);
  const occupied = new Map<string, number>();
  const finishBucket = `track:${TRACK_LENGTH}`;
  const finishSlots = finishLineSlots(
    candidates.filter(({ bucket }) => bucket === finishBucket).map(({ racer }) => racer),
    slotCounts.get(finishBucket) ?? 0,
  );

  return candidates.map(({ racer, pose, bucket }) => {
    let slotIndex = finishSlots.get(racer);
    if (slotIndex === undefined) {
      slotIndex = occupied.get(bucket) ?? 0;
      occupied.set(bucket, slotIndex + 1);
    }
    const slotCount = slotCounts.get(bucket) ?? 1;
    return {
      ...racer,
      slotIndex,
      slotCount,
      pieceScale: placementScale(pose, slotCount),
      world: slotWorldPosition(pose, slotIndex, slotCount),
      tangent: pose.tangent,
    };
  });
}

export function pathBetween(from: number, to: number): number[] {
  if (from === to) return [];
  const direction = to > from ? 1 : -1;
  const path: number[] = [];
  for (let step = from + direction; direction > 0 ? step <= to : step >= to; step += direction) path.push(step);
  return path;
}
