import { describe, expect, it, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import App from "../App.jsx";

describe("App default (bare, unconfigured) landing", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("shows the CRM-first landing screen, not the manual setup screen or the chatbot directly", () => {
    // Regression: this project is an embeddable widget, not a standalone
    // product -- opening the dev server with no embed config and no URL
    // params used to jump straight into the manual setup screen, which
    // isn't a realistic first impression of "does my API key/login work".
    render(<App />);
    expect(screen.getByText(/Open the Demo CRM/i)).toBeInTheDocument();
    expect(screen.queryByText(/Connect to QueryMate/i)).not.toBeInTheDocument();
  });

  it("still reaches the manual setup screen one click away", () => {
    render(<App />);
    fireEvent.click(screen.getByText(/Configure manually/i));
    expect(screen.getByText(/Connect to QueryMate/i)).toBeInTheDocument();
  });
});
