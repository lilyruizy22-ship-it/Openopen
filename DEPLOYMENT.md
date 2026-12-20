# OpenFrame on Render

Run one Uvicorn process on the free service. Build with `bash prepare.sh` and start with `uvicorn studio:app --host 0.0.0.0 --port $PORT --no-access-log`. Health path is /api/health. The build collects static assets and installs dependencies. Edit mobile.js and mobile.css for the live controls.

The public OAuth client is registered for this Render origin and the exact /auth/callback address. It uses authorization code flow with PKCE, profile and private repository read access. The public client ID is not a credential. Keep tokens out of files, frontend code and logs. Session cookies contain opaque IDs. Server-side sessions expire within an hour, or on logout or restart. No refresh token is retained. Only the configured account is admitted. The authenticated Space endpoint /render_video takes an image, motion prompt, duration, resolution and confirmation, and returns the MP4 in its second output. The private Gradio Space maintains its own code. The legacy ComfyUI module is inactive.

The free GPU queue has limits. Uploads pass through Render to Hugging Face. The local browser retains temporary job references. Render clips expire after 30 minutes or a restart. Sign out on shared devices and save downloads before expiry. Avoid request logs, analytics and paid fallback. The consent and text checks do not verify ages from pixels.

Run pytest after preparing static assets and installing requirements-dev.txt. The authenticated sunset test uses free GPU quota. It accepts no user content.
