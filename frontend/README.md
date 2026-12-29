# BriefReady frontend

React, Vite and Tailwind CSS. The project includes local fonts and three saved examples from the team's AI engine evaluation.

## Run locally

Use Node.js 22.12+ or 24. From the frontend folder run

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite. Select **Landing page** and **Preview saved result** to explore the review, checklist, questions and brief without an API. The preview uses the matching saved Gemini response. Editing the sample text disables that preview.

## Connect the team's API

**Analyze request** always calls the backend. In development Vite forwards `POST /analyze` to `http://127.0.0.1:8001/analyze`. For a different server, copy `.env.example` to `.env.local`, set `VITE_API_BASE_URL` to the public API base URL (e.g. `https://api.example.com`), then restart Vite. The app adds `/analyze` to that URL.

- Send JSON with `Content-Type: application/json` and the field `project_request`.
- Return the full dictionary from `analyze_request(project_request)` directly. See `src/examples.json` for complete examples. The client uses `original_request` for evidence offsets.
- For separate origins, allow the frontend's exact origin, POST and Content-Type in backend CORS settings. Use HTTPS for a hosted frontend and API.
- Keep live provider credentials on the backend. Vite exposes public build variables to visitors. The app labels responses with `metadata.mock` set to true as test output.
- The browser waits up to 120 seconds. Users can cancel and retry. Keep any proxy timeouts in mind.

## Production

Set the hosting project's root to `frontend`, build with `npm run build`, and publish `dist`. Set `VITE_API_BASE_URL` before building, or route both `/analyze` and `/api/v1/*` to the backend at the same origin. Rebuild after changing this setting. The development proxy only runs in the Vite development server.

## Verify the handoff

1. Analyze an original request with login, payments and a vague deadline such as “ASAP”. Check the service returns a live result without a test or example notice.
2. Check a source quote against its highlight. Review unclear wording, missing details and the client questions.
3. Edit and copy the questions, tick confirmed items, then edit and download the brief. The questions for sending and the brief are separate editable copies.
4. Review a previous result through **Recent briefs**. This history lives in the current tab's memory and clears on refresh. Download any work you need to keep.

File imports read UTF-8 text locally. The browser sends the text only when you choose **Analyze request**. Clipboard buttons work on localhost or HTTPS with browser permission.
