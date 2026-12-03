# Pilot research console

React/Vite UI for inspecting the retained mini-SWE-agent Control/Treatment pilot. The Python API in `scripts/serve_console_api.py` reads run artifacts and separate manual annotations; this frontend does not call the coding model to display results.

From the repository root, run `powershell -ExecutionPolicy Bypass -File .\scripts\start_console_ui.ps1`, then open the URL printed by Vite. The API must answer at `http://127.0.0.1:8765/api/health`. Starting `npm run dev` alone leaves API requests without a backend.

Experiment History groups the pilot pair. Experiment Detail contains Overview, preliminary manual Phase Analysis, manual Skill Adherence, Trajectory Viewer and Artifacts. The New Experiment pilot flow opens the retained pair; it does not launch a new agent. The existing local run adapter supports one No Skill run at a time. Fixed Skill launch, skill upload, automated adherence evaluation and latent phase modeling are not implemented.

Checks: `npm run lint` and `npm run build` from this directory. See the root README for the demo path.
