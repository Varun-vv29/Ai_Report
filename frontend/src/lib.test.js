import { expect, test } from "vitest";
import { fallbackNote, fmtMs, fmtPct, pctColor, SETUP_COLORS } from "./lib";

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

test("fallbackNote names backup models only", () => {
  expect(fallbackNote({ "gemini-3.5-flash": 17 }, "gemini-3.5-flash")).toBe(null);
  expect(fallbackNote(undefined, "gemini-3.5-flash")).toBe(null);
  expect(fallbackNote({ "gemini-3.5-flash": 17, "gemini-3.8-flash": 3 }, "gemini-3.5-flash")).toBe(
    "3 answered by gemini-3.8-flash",
  );
  expect(
    fallbackNote({ "gemini-3.5-flash": 16, "gemini-3.8-flash": 3, "gemini-2.5-flash": 1 }, "gemini-3.5-flash"),
  ).toBe("3 answered by gemini-3.8-flash, 1 by gemini-2.5-flash");
});
