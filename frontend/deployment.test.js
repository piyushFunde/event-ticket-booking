import { expect, test, vi } from "vitest";

test("production requests use the HTTPS API origin", async () => {
  vi.stubEnv("VITE_API_ORIGIN", "https://api.example");
  try {
    const { apiUrl } = await import("./apiUrl");
    expect(apiUrl("/events")).toBe("https://api.example/api/events");
  } finally {
    vi.unstubAllEnvs();
  }
});
