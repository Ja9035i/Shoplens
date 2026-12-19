import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import ProductRow from "./ProductRow";

// Made-up products (not real H&M data).
const make = (id: string, name: string) => ({
  article_id: id,
  name,
  product_type: "T-shirt",
  product_group: "Garment Upper body",
  colour: "Blue",
  department: "Jersey",
  description: null,
});

describe("ProductRow", () => {
  it("shows the title and every product", () => {
    render(
      <ProductRow
        title="Trending now"
        state={{ status: "ready", products: [make("1", "Shirt A"), make("2", "Shirt B")] }}
      />,
    );
    screen.getByRole("heading", { name: "Trending now" });
    screen.getByText("Shirt A");
    screen.getByText("Shirt B");
  });

  it("shows a loading state", () => {
    render(<ProductRow title="Trending now" state={{ status: "loading" }} />);
    screen.getByRole("status", { name: "Loading products" });
  });

  it("shows an empty state", () => {
    render(<ProductRow title="Trending now" state={{ status: "ready", products: [] }} />);
    screen.getByText("No products to show yet.");
  });

  it("shows the error message", () => {
    render(
      <ProductRow
        title="Trending now"
        state={{ status: "error", message: "Could not reach the API" }}
      />,
    );
    expect(screen.getByRole("alert").textContent).toContain("Could not reach the API");
  });
});
