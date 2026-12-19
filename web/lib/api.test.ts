import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchTrending } from "./api";

// A made-up product, in the same shape the API sends.
const shirt = {
  article_id: "0000000001",
  name: "Test shirt",
  product_type: "T-shirt",
  product_group: "Garment Upper body",
  colour: "Black",
  department: "Jersey",
  description: null,
};

// Replace the browser's fetch with a fake, so no real API is needed.
function fakeFetch(response: Partial<Response> | Error) {
  const fake =
    response instanceof Error
      ? vi.fn().mockRejectedValue(response)
      : vi.fn().mockResolvedValue(response);
  vi.stubGlobal("fetch", fake);
  return fake;
}

afterEach(() => vi.unstubAllGlobals());

describe("fetchTrending", () => {
  it("asks the API for /trending and returns the products", async () => {
    const fake = fakeFetch({ ok: true, json: async () => [shirt] });

    const products = await fetchTrending();

    expect(String(fake.mock.calls[0][0])).toMatch(/\/trending$/);
    expect(products).toEqual([shirt]);
  });

  it("keeps a missing description as null", async () => {
    fakeFetch({ ok: true, json: async () => [shirt] });

    const [product] = await fetchTrending();

    expect(product.description).toBeNull();
  });

  it("throws with the status code when the API answers with an error", async () => {
    fakeFetch({ ok: false, status: 500 });

    await expect(fetchTrending()).rejects.toThrow("500");
  });

  it("throws a plain message when the API cannot be reached", async () => {
    fakeFetch(new TypeError("Failed to fetch"));

    await expect(fetchTrending()).rejects.toThrow("Could not reach the API");
  });
});
