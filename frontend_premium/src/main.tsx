import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { BrowserDemoAdapter } from "./adapters";
import { demoSnapshot } from "./demoFixture";
import "./styles.css";

const demoAdapter = new BrowserDemoAdapter();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App
      mode="preview"
      snapshot={demoSnapshot}
      onEvent={(event) => demoAdapter.send(event)}
    />
  </StrictMode>,
);
