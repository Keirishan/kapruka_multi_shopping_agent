import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ProductCard } from "@/components/ProductCard";

describe("ProductCard", () => {
  it("shows a customer-friendly available recommendation", () => {
    render(
      <ProductCard
        selected={false}
        onToggle={vi.fn()}
        onAlternatives={vi.fn()}
        product={{
          id: "KAP-1",
          name: "Birthday Cake",
          category: "cakes",
          price: 6500,
          currency: "LKR",
          available: true,
          delivery_tags: ["same-day"],
          reason: "Fits the birthday and delivery date.",
          confidence: 94,
        }}
      />,
    );
    expect(screen.getByText("Birthday Cake")).toBeInTheDocument();
    expect(screen.getByText("Available")).toBeInTheDocument();
    expect(screen.getByText(/6,500/)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /add birthday cake to cart/i }),
    ).toBeInTheDocument();
  });

  it("prevents adding an unavailable product", () => {
    render(
      <ProductCard
        selected={false}
        onToggle={vi.fn()}
        onAlternatives={vi.fn()}
        product={{
          id: "KAP-2",
          name: "Unavailable Hamper",
          category: "hampers",
          price: 8900,
          currency: "LKR",
          available: false,
          delivery_tags: [],
          reason: "Temporarily out of stock.",
          confidence: 80,
        }}
      />,
    );
    expect(screen.getByText("Unavailable")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /add unavailable hamper to cart/i }),
    ).toBeDisabled();
  });
});
