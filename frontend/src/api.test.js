import { afterEach, expect, test, vi } from "vitest";
import { post } from "./api";

afterEach(() => vi.unstubAllGlobals());

test("a refused request keeps the server's own message", async () => {
  const detail = "No Gemini API key found. Put the line GEMINI_API_KEY=your-key in backend/.env";
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify({ detail }), { status: 400, statusText: "Bad Request" })),
  );
  const err = await post("/run").catch((e) => e);
  expect(err.status).toBe(400);
  expect(err.detail).toBe(detail);
});
