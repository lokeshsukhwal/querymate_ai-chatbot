import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import EmptyState from "../components/ChatWidget/EmptyState.jsx";

describe("EmptyState", () => {
  it("invokes the callback with suggestion text when clicked", () => {
    const onSuggestionClick = vi.fn();
    render(<EmptyState onSuggestionClick={onSuggestionClick} />);
    const button = screen.getAllByRole("button")[0];
    fireEvent.click(button);
    expect(onSuggestionClick).toHaveBeenCalledWith(button.textContent);
  });
});
