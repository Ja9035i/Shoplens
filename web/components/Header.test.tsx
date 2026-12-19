import { render, screen } from "@testing-library/react";
import { describe, it } from "vitest";
import Header from "./Header";

describe("Header", () => {
  it("shows the logo, a search box and a cart link", () => {
    render(<Header />);
    screen.getByRole("link", { name: "ShopLens" });
    screen.getByRole("searchbox", { name: "Search products" });
    screen.getByRole("link", { name: "Cart" });
  });
});
