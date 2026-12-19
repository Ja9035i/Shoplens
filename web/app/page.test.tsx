import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import Home from "./page";
import type { Product } from "@/lib/api";

// A plain function stands in for the real API call, so the test needs no server.
// (vi.fn() would keep its own copy of a rejected promise, and Vitest reports
// that copy as an unhandled error. A plain function has no such copy.)
const fake = vi.hoisted(() => ({
  run: (() => Promise.resolve([])) as () => Promise<Product[]>,
}));
vi.mock("@/lib/api", () => ({ fetchTrending: () => fake.run() }));

// A made-up product (not real H&M data).
const shirt: Product = {
  article_id: "0000000001",
  name: "Test Shirt",
  product_type: "T-shirt",
  product_group: "Garment Upper body",
  colour: "Blue",
  department: "Jersey",
  description: null,
};

describe("Home page", () => {
  it("shows loading first, then the trending products", async () => {
    fake.run = () => Promise.resolve([shirt]);
    render(<Home />);
    screen.getByRole("status", { name: "Loading products" });
    await screen.findByText("Test Shirt");
  });

  it("shows an empty message when there are no products", async () => {
    fake.run = () => Promise.resolve([]);
    render(<Home />);
    await screen.findByText("No products to show yet.");
  });

  it("shows the error when the API fails", async () => {
    fake.run = () => Promise.reject(new Error("Could not reach the API"));
    render(<Home />);
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Could not reach the API");
  });
});
