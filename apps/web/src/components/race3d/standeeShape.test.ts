import { describe, expect, it } from "vitest";
import { signedArea, simplifyPolyline, standeeOutline, traceOuterBoundary } from "./standeeShape";

type Rgba = [number, number, number, number];

function image(width: number, height: number, paint: (x: number, y: number) => Rgba | null) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y += 1) for (let x = 0; x < width; x += 1) {
    const colour = paint(x, y);
    if (colour) data.set(colour, (y * width + x) * 4);
  }
  return data;
}

describe("traceOuterBoundary", () => {
  it("walks the outline of a rectangle back to its start", () => {
    const mask = new Uint8Array(5 * 4);
    for (let y = 1; y <= 2; y += 1) for (let x = 1; x <= 3; x += 1) mask[y * 5 + x] = 1;
    const loop = traceOuterBoundary(mask, 5, 4);
    expect(loop[0]).toEqual({ x: 1, y: 1 });
    expect(loop).toHaveLength(10); // perimeter of a 3x2 block in unit edges
    expect(Math.abs(signedArea(loop))).toBe(6);
  });

  it("follows concave notches", () => {
    // An L shape: 3x3 block missing its top-right pixel.
    const mask = new Uint8Array(9).fill(1);
    mask[2] = 0;
    const loop = traceOuterBoundary(mask, 3, 3);
    expect(Math.abs(signedArea(loop))).toBe(8);
  });
});

describe("simplifyPolyline", () => {
  it("drops collinear points", () => {
    expect(simplifyPolyline([{ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 2, y: 0 }, { x: 2, y: 2 }], 0.1))
      .toEqual([{ x: 0, y: 0 }, { x: 2, y: 0 }, { x: 2, y: 2 }]);
  });
});

describe("standeeOutline", () => {
  it("returns a normalised counter-clockwise outline and the rim paint colour", () => {
    // 20x40 token: purple rim two pixels wide, black ink line, yellow body,
    // plus a stray opaque speck that must be ignored.
    const outline = standeeOutline(image(24, 40, (x, y) => {
      if (x === 23 && y === 0) return [0, 255, 0, 255];
      if (x >= 20) return null;
      const rim = Math.min(x, y, 19 - x, 39 - y);
      if (rim < 2) return [168, 112, 216, 255];
      if (rim < 3) return [10, 10, 10, 255];
      return [250, 220, 40, 255];
    }), 24, 40)!;
    expect(outline.edgeColor).toBe("#a870d8");
    expect(signedArea(outline.points)).toBeGreaterThan(0);
    const xs = outline.points.map((point) => point.x);
    const ys = outline.points.map((point) => point.y);
    expect(Math.min(...xs)).toBeCloseTo(0);
    expect(Math.max(...xs)).toBeCloseTo(20 / 24);
    expect(Math.min(...ys)).toBeCloseTo(0);
    expect(Math.max(...ys)).toBeCloseTo(1);
    expect(outline.points.length).toBe(4);
  });

  it("gives up on an empty image", () => {
    expect(standeeOutline(new Uint8ClampedArray(16), 2, 2)).toBeNull();
  });
});
