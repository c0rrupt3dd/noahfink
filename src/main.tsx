import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { bindViewportHeight } from "./lib/viewport";
import "./index.css";
import App from "./App";

bindViewportHeight();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
