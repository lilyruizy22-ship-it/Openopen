# Deploying OpenFrame

## Before you start

OpenFrame is the web interface and job API. It is **not** a video model or GPU.
A working generation requires all three pieces:

1. This FastAPI app.
2. A running ComfyUI server with an image-to-video workflow in API format.
3. A compatible model installed in that ComfyUI environment.

A free web host can often serve the interface, but generally cannot run video inference. Free GPU sessions are temporary and may be unavailable. Check each provider's current acceptable-use rules before uploading content; do not assume a provider permits intimate/adult generation.

## Deploy the API

The included `render.yaml` is a starting point for a Render web service. Create a new service from this repository/ZIP after putting it in a Git repository. Set the environment variables shown in the dashboard. Free services may sleep, have ephemeral storage, or impose limits; generated files and in-memory jobs can disappear on restart.

`COMFYUI_URL` must be reachable by the API server over HTTPS in a real deployment. `127.0.0.1` only works when ComfyUI is running in the same machine/container.

## Configure the workflow

1. Open ComfyUI and load your image-to-video workflow.
2. Export **API format** (not the regular UI workflow).
3. Put the exported JSON at `workflows/workflow_api.json`.
4. Find the node IDs for the image loader, positive prompt text input, and video output.
5. Set `IMAGE_NODE_ID`, `TEXT_NODE_ID`, and optionally `OUTPUT_NODE_ID`.

Different workflows use different node classes and input names. The adapter currently patches `inputs.image` and `inputs.text`. If your workflow expects other names, edit `patch_workflow()` in `server.py`.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn server:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`. For Android testing on the same Wi-Fi, open the computer's LAN IP and port 8000. The computer must remain on and reachable.

## Reality check: free hosting

There is no dependable, always-on, $0 GPU service promised by this project. A free host may sleep, and a free GPU notebook may disconnect or deny GPU access. The site can be deployed independently, but generation only works while the configured ComfyUI endpoint is online and reachable.
