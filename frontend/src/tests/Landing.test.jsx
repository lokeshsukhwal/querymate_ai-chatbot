import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import Landing from "../components/Landing.jsx";

describe("Landing", () => {
  it("links to the demo CRM login as the primary call to action", () => {
    render(<Landing onManualSetup={vi.fn()} />);
    const cta = screen.getByText(/Open the Demo CRM/i);
    expect(cta.closest("a")).toHaveAttribute("href", expect.stringContaining("/crm/login"));
  });

  it("calls onManualSetup when the escape-hatch button is clicked", () => {
    const onManualSetup = vi.fn();
    render(<Landing onManualSetup={onManualSetup} />);
    fireEvent.click(screen.getByText(/Configure manually/i));
    expect(onManualSetup).toHaveBeenCalledTimes(1);
  });
});
