import { useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Streamlit,
  withStreamlitConnection,
  type ComponentProps,
} from "streamlit-component-lib";
import { App } from "./App";
import type { AnalysisSnapshot, UIEvent } from "./contracts";
import "./styles.css";

interface StreamlitArgs {
  snapshot?: AnalysisSnapshot | null;
  well_options?: string[];
  files_by_well?: Record<string, string[]>;
  intervals_by_file?: Record<string, { from: number; to: number; unit?: string }[]>;
  processing?: boolean;
  error?: string | null;
}

function StreamlitView({ args }: ComponentProps & { args: StreamlitArgs }) {
  useEffect(() => {
    const root = document.getElementById("root");
    if (!root) return;
    Streamlit.setFrameHeight();
    const observer = new ResizeObserver(() => Streamlit.setFrameHeight());
    observer.observe(root);
    return () => observer.disconnect();
  }, []);

  const send = (event: UIEvent) => Streamlit.setComponentValue(event);

  return (
    <App
      mode="streamlit"
      snapshot={args.snapshot ?? null}
      wellOptions={args.well_options}
      filesByWell={args.files_by_well}
      intervalsByFile={args.intervals_by_file}
      processing={args.processing}
      error={args.error}
      onEvent={send}
    />
  );
}

const ConnectedStreamlitView = withStreamlitConnection<StreamlitArgs>(StreamlitView);

createRoot(document.getElementById("root")!).render(<ConnectedStreamlitView />);
