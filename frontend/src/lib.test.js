import { expect, test } from "vitest";
import { fmtMs, fmtPct, pctColor, SETUP_COLORS } from "./lib";

test("pctColor bands", () => {
  expect(pctColor(80)).toBe("green");
  expect(pctColor(79.9)).toBe("amber");
  expect(pctColor(50)).toBe("amber");
  expect(pctColor(49.9)).toBe("red");
  expect(pctColor(null)).toBe("zinc");
});

test("formatters handle null", () => {
  expect(fmtPct(null)).toBe("—");
  expect(fmtPct(66.7)).toBe("66.7%");
  expect(fmtMs(1234)).toBe("1.2 s");
  expect(fmtMs(null)).toBe("—");
});

test("setup colours", () => {
  expect(SETUP_COLORS).toEqual({ flash: "indigo", lite: "amber" });
});
