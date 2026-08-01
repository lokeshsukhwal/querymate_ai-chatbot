import React, { useState } from "react";
import PropTypes from "prop-types";
import { RuntimeConfigProvider, useRuntimeConfig } from "./context/RuntimeConfigContext.jsx";
import ChatWidget from "./components/ChatWidget/ChatWidget.jsx";
import SetupScreen from "./components/SetupScreen.jsx";
import Landing from "./components/Landing.jsx";

function AppShell() {
  const { isConfigured, saveConfig } = useRuntimeConfig();
  // Only reached when there's no embed config AND no complete URL params --
  // every README testing scenario passes a full query string and lands
  // straight in ChatWidget, unaffected by this. A genuinely bare visit (just
  // opening the dev server with nothing in the URL) shows the CRM-first
  // landing screen instead of the manual setup screen, since a standalone
  // chatbot with no host around it was never the realistic thing to demo --
  // the manual setup screen is one click away for people who want it.
  const [showManualSetup, setShowManualSetup] = useState(false);

  if (!isConfigured) {
    if (!showManualSetup) {
      return <Landing onManualSetup={() => setShowManualSetup(true)} />;
    }
    return <SetupScreen onSave={saveConfig} />;
  }
  return <ChatWidget />;
}

export default function App({ embedConfig }) {
  return (
    <RuntimeConfigProvider config={embedConfig}>
      <AppShell />
    </RuntimeConfigProvider>
  );
}

App.propTypes = {
  embedConfig: PropTypes.object,
};

App.defaultProps = {
  embedConfig: {},
};
