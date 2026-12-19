import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import ProductCard from "./ProductCard";

// A made-up product (not real H&M data).
const shirt = {
  article_id: "0000000001",
  name: "Test Shirt",
  product_type: "T-shirt",
  product_group: "Garment Upper body",
  colour: "Blue",
  department: "Jersey",
  description: null,
};

describe("ProductCard", () => {
  it("shows the name, colour and type", () => {
    render(<ProductCard product={shirt} />);
    // getByText throws if the text is missing, so finding it is the check.
    screen.getByText("Test Shirt");
    screen.getByText("Blue · T-shirt");
  });

  it("keeps a 3:4 box for the image", () => {
    render(<ProductCard product={shirt} />);
    expect(screen.getByTestId("product-image").className).toContain("aspect-[3/4]");
  });
});
