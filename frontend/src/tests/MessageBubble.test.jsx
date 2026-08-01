import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import MessageBubble from "../components/ChatWidget/MessageBubble.jsx";

describe("MessageBubble", () => {
  it("renders user message content", () => {
    render(
      <MessageBubble message={{ role: "user", content: "Hello there", sql_used: null }} />
    );
    expect(screen.getByText("Hello there")).toBeInTheDocument();
  });

  it("shows the SQL details toggle when sql_used is present", () => {
    render(
      <MessageBubble
        message={{ role: "assistant", content: "Here you go", sql_used: "SELECT 1" }}
      />
    );
    expect(screen.getByText("View query used")).toBeInTheDocument();
  });

  it("does not show SQL details when sql_used is absent", () => {
    render(<MessageBubble message={{ role: "assistant", content: "Hi", sql_used: null }} />);
    expect(screen.queryByText("View query used")).not.toBeInTheDocument();
  });
});
