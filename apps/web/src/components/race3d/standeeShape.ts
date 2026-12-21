/**
 * Turns a racer token cut-out (RGBA pixels) into the outline of a chunky
 * wooden standee, plus the paint colour of its side edges. The physical
 * Magical Athlete racers are thick wooden pieces whose sides are painted in
 * the same colour as the outline printed around each illustration, so the
 * outermost opaque pixels of the token tell us that colour.
 */
export type Point = { x: number; y: number };

export interface StandeeOutline {
  /** Outline in normalised token space: x in [0, 1] left→right, y in [0, 1] bottom→top. */
  points: Point[];
  /** Hex colour of the painted side edge, e.g. "#a46fd6". */
  edgeColor: string;
}

const ALPHA_THRESHOLD = 128;

function opaque(data: ArrayLike<number>, width: number, height: number, x: number, y: number): boolean {
  if (x < 0 || y < 0 || x >= width || y >= height) return false;
  return data[(y * width + x) * 4 + 3] >= ALPHA_THRESHOLD;
}

/** Labels 4-connected opaque regions and returns the pixels of the largest one. */
function largestRegion(data: ArrayLike<number>, width: number, height: number): Uint8Array {
  const label = new Int32Array(width * height).fill(-1);
  let best = -1;
  let bestSize = 0;
  let next = 0;
  const stack: number[] = [];
  for (let start = 0; start < width * height; start += 1) {
    if (label[start] !== -1 || data[start * 4 + 3] < ALPHA_THRESHOLD) continue;
    let size = 0;
    label[start] = next;
    stack.push(start);
    while (stack.length) {
      const index = stack.pop()!;
      size += 1;
      const x = index % width;
      const y = (index - x) / width;
      for (const [nx, ny] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) {
        if (!opaque(data, width, height, nx, ny)) continue;
        const neighbour = ny * width + nx;
        if (label[neighbour] !== -1) continue;
        label[neighbour] = next;
        stack.push(neighbour);
      }
    }
    if (size > bestSize) {
      bestSize = size;
      best = next;
    }
    next += 1;
  }
  const mask = new Uint8Array(width * height);
  for (let index = 0; index < mask.length; index += 1) mask[index] = label[index] === best && best !== -1 ? 1 : 0;
  return mask;
}

/**
 * Walks the outer boundary of a binary mask along pixel edges (corner
 * coordinates, y down) and returns the closed loop of corners.
 */
export function traceOuterBoundary(mask: Uint8Array, width: number, height: number): Point[] {
  const filled = (x: number, y: number) => x >= 0 && y >= 0 && x < width && y < height && mask[y * width + x] === 1;
  let startIndex = -1;
  for (let index = 0; index < mask.length; index += 1) if (mask[index]) { startIndex = index; break; }
  if (startIndex < 0) return [];
  // The first filled pixel in scan order has nothing above it, so its top
  // edge lies on the outer boundary. Walk corner to corner keeping the
  // filled pixels on the right-hand side of travel (y points down).
  const startX = startIndex % width;
  const startY = (startIndex - startX) / width;
  const steps = [[1, 0], [0, 1], [-1, 0], [0, -1]] as const; // E, S, W, N
  let x = startX;
  let y = startY;
  let dir = 0;
  const points: Point[] = [];
  const limit = 4 * (width + 1) * (height + 1);
  for (let guard = 0; guard < limit; guard += 1) {
    points.push({ x, y });
    x += steps[dir][0];
    y += steps[dir][1];
    if (x === startX && y === startY && dir === 3) break;
    // Pixels around corner (x, y): tl, tr, bl, br.
    const tl = filled(x - 1, y - 1);
    const tr = filled(x, y - 1);
    const bl = filled(x - 1, y);
    const br = filled(x, y);
    const aheadLeft = [tr, br, bl, tl][dir];
    const aheadRight = [br, bl, tl, tr][dir];
    if (aheadLeft) dir = (dir + 3) % 4;
    else if (!aheadRight) dir = (dir + 1) % 4;
  }
  return points;
}

function perpendicularDistance(point: Point, start: Point, end: Point): number {
  const dx = end.x - start.x;
  const dy = end.y - start.y;
  const length = Math.hypot(dx, dy);
  if (length === 0) return Math.hypot(point.x - start.x, point.y - start.y);
  return Math.abs(dy * point.x - dx * point.y + end.x * start.y - end.y * start.x) / length;
}

/** Ramer–Douglas–Peucker simplification of an open polyline. */
export function simplifyPolyline(points: Point[], tolerance: number): Point[] {
  if (points.length < 3) return points.slice();
  let maxDistance = 0;
  let split = 0;
  for (let index = 1; index < points.length - 1; index += 1) {
    const distance = perpendicularDistance(points[index], points[0], points[points.length - 1]);
    if (distance > maxDistance) { maxDistance = distance; split = index; }
  }
  if (maxDistance <= tolerance) return [points[0], points[points.length - 1]];
  const left = simplifyPolyline(points.slice(0, split + 1), tolerance);
  const right = simplifyPolyline(points.slice(split), tolerance);
  return [...left.slice(0, -1), ...right];
}

function simplifyLoop(points: Point[], tolerance: number): Point[] {
  if (points.length < 4) return points.slice();
  // Split the loop at its farthest point from the start so both halves are open polylines.
  let far = 0;
  let farDistance = -1;
  for (let index = 0; index < points.length; index += 1) {
    const distance = Math.hypot(points[index].x - points[0].x, points[index].y - points[0].y);
    if (distance > farDistance) { farDistance = distance; far = index; }
  }
  const first = simplifyPolyline(points.slice(0, far + 1), tolerance);
  const second = simplifyPolyline([...points.slice(far), points[0]], tolerance);
  return [...first.slice(0, -1), ...second.slice(0, -1)];
}

function toHex(value: number): string {
  return Math.max(0, Math.min(255, Math.round(value))).toString(16).padStart(2, "0");
}

/** Most common (coarsely quantised) colour among the outermost opaque pixels. */
export function dominantEdgeColor(data: ArrayLike<number>, width: number, height: number, mask: Uint8Array): string {
  const buckets = new Map<number, { count: number; r: number; g: number; b: number }>();
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      if (!mask[y * width + x]) continue;
      const border = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => {
        const nx = x + dx;
        const ny = y + dy;
        return nx < 0 || ny < 0 || nx >= width || ny >= height || !mask[ny * width + nx];
      });
      if (!border) continue;
      // Step one pixel inwards too: the very edge is often anti-aliased.
      for (const [sx, sy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const px = x + sx;
        const py = y + sy;
        if (px < 0 || py < 0 || px >= width || py >= height || !mask[py * width + px]) continue;
        const offset = (py * width + px) * 4;
        if (data[offset + 3] < 220) continue;
        const r = data[offset];
        const g = data[offset + 1];
        const b = data[offset + 2];
        // Skip the black ink line that often sits just inside the coloured rim.
        if (Math.max(r, g, b) < 60) continue;
        const key = ((r >> 5) << 6) | ((g >> 5) << 3) | (b >> 5);
        const bucket = buckets.get(key) ?? { count: 0, r: 0, g: 0, b: 0 };
        bucket.count += 1; bucket.r += r; bucket.g += g; bucket.b += b;
        buckets.set(key, bucket);
      }
    }
  }
  let best: { count: number; r: number; g: number; b: number } | undefined;
  for (const bucket of buckets.values()) if (!best || bucket.count > best.count) best = bucket;
  if (!best) return "#d9c39a";
  return `#${toHex(best.r / best.count)}${toHex(best.g / best.count)}${toHex(best.b / best.count)}`;
}

/** Signed area (positive = counter-clockwise in y-up space). */
export function signedArea(points: Point[]): number {
  let area = 0;
  for (let index = 0; index < points.length; index += 1) {
    const a = points[index];
    const b = points[(index + 1) % points.length];
    area += a.x * b.y - b.x * a.y;
  }
  return area / 2;
}

export function standeeOutline(data: ArrayLike<number>, width: number, height: number, tolerance = 1.4): StandeeOutline | null {
  if (width <= 0 || height <= 0) return null;
  const mask = largestRegion(data, width, height);
  const corners = traceOuterBoundary(mask, width, height);
  if (corners.length < 3) return null;
  const simplified = simplifyLoop(corners, tolerance);
  if (simplified.length < 3) return null;
  let points = simplified.map((point) => ({ x: point.x / width, y: 1 - point.y / height }));
  if (signedArea(points) < 0) points = points.reverse();
  return { points, edgeColor: dominantEdgeColor(data, width, height, mask) };
}
