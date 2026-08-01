import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { RuntimeConfigProvider, useRuntimeConfig } from "../context/RuntimeConfigContext.jsx";

const EMBED_CONFIG_BASE = {
  customerId: "demo-customer",
  userId: "alice",
  sessionToken: "crm-session-1",
  aiEngine: "gemini",
  aiModel: "gemini-flash-latest",
  apiKey: "AIzaTestKey",
  allowedTables: ["customers"],
};

function Probe() {
  const { isEmbedded, settingsUrl } = useRuntimeConfig();
  return (
    <div>
      <span data-testid="embedded">{String(isEmbedded)}</span>
      <span data-testid="settings-url">{settingsUrl ?? "none"}</span>
    </div>
  );
}

describe("RuntimeConfigContext settingsUrl passthrough", () => {
  it("exposes settingsUrl when the host embed config supplies one", () => {
    render(
      <RuntimeConfigProvider config={{ ...EMBED_CONFIG_BASE, settingsUrl: "/crm/settings" }}>
        <Probe />
      </RuntimeConfigProvider>
    );

    expect(screen.getByTestId("embedded").textContent).toBe("true");
    expect(screen.getByTestId("settings-url").textContent).toBe("/crm/settings");
  });

  it("defaults settingsUrl to null for a host that doesn't supply one", () => {
    // This is the real-JD integration case: a genuine host platform has no
    // reason to know about /crm/settings, so the widget must not surface an
    // in-widget settings control unless the host explicitly opts in.
    render(
      <RuntimeConfigProvider config={EMBED_CONFIG_BASE}>
        <Probe />
      </RuntimeConfigProvider>
    );

    expect(screen.getByTestId("embedded").textContent).toBe("true");
    expect(screen.getByTestId("settings-url").textContent).toBe("none");
  });
});
