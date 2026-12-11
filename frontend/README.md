# Parallel World frontend

The operations console uses the FastAPI campus geometry, timetables, scenario parser, simulator, and optimization results. The 3D campus supports orbit, zoom, and building selection. The 2D plan and building inventory offer keyboard-accessible ways to inspect the same campus.

Start the backend from the repository root using the Python environment with the `backend` and `optimization` extras installed.

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a separate terminal.

```powershell
cd frontend
npm ci
npm run dev
```

Vite proxies `/api` to the local backend. For a static deployment, route `/api` to FastAPI on the same origin or set `VITE_API_BASE_URL` at build time and configure the allowed backend origin. The frontend builds with `npm run build`. Use `npm run contracts` after changes to the shared OpenAPI artifact.

Movement Explorer plots cohort transitions from the selected timetable. Its violet path and single animated marker show estimated travel on the campus graph. Playback speed controls the visualization. Classroom restriction colors remain independent of routes. In floor isolation mode, the viewer shows the selected floor's route segments.
