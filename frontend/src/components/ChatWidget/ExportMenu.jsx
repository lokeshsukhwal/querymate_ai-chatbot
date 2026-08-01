import React, { useState } from "react";
import PropTypes from "prop-types";
import { useApiServices } from "../../hooks/useApiServices.js";

export default function ExportMenu({ conversationId }) {
  const { conversationService } = useApiServices();
  const [open, setOpen] = useState(false);

  const handleExport = (format) => {
    const url = conversationService.exportUrl(conversationId, format);
    window.open(url, "_blank", "noopener,noreferrer");
    setOpen(false);
  };

  return (
    <div className="querymate-export-menu">
      <button type="button" className="querymate-btn-secondary" onClick={() => setOpen((v) => !v)}>
        Export ▾
      </button>
      {open && (
        <div className="querymate-export-dropdown">
          <button type="button" onClick={() => handleExport("pdf")}>
            Export as PDF
          </button>
          <button type="button" onClick={() => handleExport("docx")}>
            Export as Word
          </button>
        </div>
      )}
    </div>
  );
}

ExportMenu.propTypes = {
  conversationId: PropTypes.string.isRequired,
};
