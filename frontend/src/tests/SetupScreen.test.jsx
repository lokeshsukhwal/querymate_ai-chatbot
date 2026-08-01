import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import SetupScreen from "../components/SetupScreen.jsx";

describe("SetupScreen", () => {
  it("does not require an API key when the mock provider is selected", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.click(screen.getByText("Start chatting"));

    expect(onSave).toHaveBeenCalledTimes(1);
    const payload = onSave.mock.calls[0][0];
    expect(payload.aiEngine).toBe("mock");
    expect(payload.customerId).toBe("demo-customer");
    expect(payload.allowedTables).toContain("invoices");
    // Regression: the backend's RuntimeContext rejects a blank api_key on
    // every request regardless of engine, so mock mode must still submit a
    // non-empty placeholder even though the field is hidden from the user.
    expect(payload.apiKey).toBeTruthy();
  });

  it("clears a stale mock placeholder key when switching to a real provider", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/AI provider/i), { target: { value: "openai" } });
    fireEvent.click(screen.getByText("Start chatting"));

    // Must be blocked (empty key), not silently submitted with the old
    // "mock-key" placeholder from the default mock selection.
    expect(onSave).not.toHaveBeenCalled();
    expect(screen.getByText(/API key is required/i)).toBeInTheDocument();
  });

  it("blocks submission when a real provider is chosen without an API key", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/AI provider/i), { target: { value: "openai" } });
    fireEvent.click(screen.getByText("Start chatting"));

    expect(onSave).not.toHaveBeenCalled();
    expect(screen.getByText(/API key is required/i)).toBeInTheDocument();
  });

  it("submits with the entered API key once a real provider is configured", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/AI provider/i), { target: { value: "anthropic" } });
    fireEvent.change(screen.getByLabelText(/API key/i), { target: { value: "sk-ant-test123" } });
    fireEvent.click(screen.getByText("Start chatting"));

    expect(onSave).toHaveBeenCalledTimes(1);
    const payload = onSave.mock.calls[0][0];
    expect(payload.aiEngine).toBe("anthropic");
    expect(payload.apiKey).toBe("sk-ant-test123");
  });

  it("submits with the entered API key once Gemini is configured", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/AI provider/i), { target: { value: "gemini" } });
    fireEvent.change(screen.getByLabelText(/API key/i), { target: { value: "AIzaSyTest123" } });
    fireEvent.click(screen.getByText("Start chatting"));

    expect(onSave).toHaveBeenCalledTimes(1);
    const payload = onSave.mock.calls[0][0];
    expect(payload.aiEngine).toBe("gemini");
    expect(payload.apiKey).toBe("AIzaSyTest123");
    expect(payload.aiModel).toBe("gemini-flash-latest");
  });

  it("submits with the entered API key once Groq is configured", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/AI provider/i), { target: { value: "groq" } });
    fireEvent.change(screen.getByLabelText(/API key/i), { target: { value: "gsk_test123" } });
    fireEvent.click(screen.getByText("Start chatting"));

    expect(onSave).toHaveBeenCalledTimes(1);
    const payload = onSave.mock.calls[0][0];
    expect(payload.aiEngine).toBe("groq");
    expect(payload.apiKey).toBe("gsk_test123");
    expect(payload.aiModel).toBe("openai/gpt-oss-20b");
  });

  it("parses the comma-separated allowed tables into an array", () => {
    const onSave = vi.fn();
    render(<SetupScreen onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/Allowed tables/i), {
      target: { value: "customers, invoices ,  deals" },
    });
    fireEvent.click(screen.getByText("Start chatting"));

    expect(onSave.mock.calls[0][0].allowedTables).toEqual(["customers", "invoices", "deals"]);
  });
});
