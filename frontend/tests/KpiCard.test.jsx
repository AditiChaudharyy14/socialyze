import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import KpiCard from "../components/KpiCard.jsx";

describe("KpiCard", () => {
  it("renders the label and value", () => {
    render(<KpiCard label="Followers" value="1,234" />);

    expect(screen.getByText("Followers")).toBeInTheDocument();
    expect(screen.getByText("1,234")).toBeInTheDocument();
  });

  it("renders an em dash placeholder when no value is given", () => {
    render(<KpiCard label="Followers" />);

    expect(screen.getByText("—")).toBeInTheDocument();
  });
});
