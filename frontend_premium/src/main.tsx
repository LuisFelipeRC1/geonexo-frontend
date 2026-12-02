import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { BrowserDemoAdapter } from "./adapters";
import { demoSnapshot, DEMO_WELLS } from "./demoFixture";
import "./styles.css";

const demoAdapter = new BrowserDemoAdapter();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App
      mode="preview"
      snapshot={demoSnapshot}
      wellOptions={[...DEMO_WELLS]}
      onEvent={(event) => demoAdapter.send(event)}
    />
  </StrictMode>,
);
