/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the FastAPI backend. Empty string in dev (Vite proxy). */
  readonly VITE_API_BASE_URL?: string;
  /** Dev-only proxy target for the backend (used by vite.config.ts). */
  readonly VITE_PROXY_TARGET?: string;
  /** Highest machine id the operator can select on the console (seed = 20). */
  readonly VITE_MACHINE_COUNT?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
