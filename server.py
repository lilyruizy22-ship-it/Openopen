import os, json, uuid, shutil, asyncio
from pathlib import Path
from typing import Dict, Any
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import httpx

load_dotenv()
BASE = Path(__file__).parent
DATA = BASE / "data"
INPUTS = DATA / "inputs"
OUTPUTS = DATA / "outputs"
for p in (INPUTS, OUTPUTS): p.mkdir(parents=True, exist_ok=True)

COMFY = os.getenv("COMFYUI_URL", "").rstrip("/")
WORKFLOW_FILE = BASE / os.getenv("WORKFLOW_FILE", "workflows/workflow_api.json")
IMAGE_NODE_ID = os.getenv("IMAGE_NODE_ID", "").strip()
TEXT_NODE_ID = os.getenv("TEXT_NODE_ID", "").strip()
OUTPUT_NODE_ID = os.getenv("OUTPUT_NODE_ID", "").strip()
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))

app = FastAPI(title="OpenFrame API", version="0.2.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])
jobs: Dict[str, Dict[str, Any]] = {}

def patch_workflow(workflow: dict, image_name: str, prompt: str) -> dict:
    wf = json.loads(json.dumps(workflow))
    if not IMAGE_NODE_ID or not TEXT_NODE_ID:
        raise ValueError("Set IMAGE_NODE_ID and TEXT_NODE_ID in .env.")
    if IMAGE_NODE_ID not in wf or TEXT_NODE_ID not in wf:
        raise ValueError("Configured node ID was not found in workflow JSON.")
    wf[IMAGE_NODE_ID].setdefault("inputs", {})["image"] = image_name
    wf[TEXT_NODE_ID].setdefault("inputs", {})["text"] = prompt
    return wf

async def run_job(job_id: str, image_path: Path, prompt: str):
    jobs[job_id]["status"] = "running"
    try:
        if not COMFY:
            raise RuntimeError("Inference is not connected. Set COMFYUI_URL in .env.")
        if not WORKFLOW_FILE.exists():
            raise RuntimeError("Workflow file missing. Export a ComfyUI API workflow to " + str(WORKFLOW_FILE))
        async with httpx.AsyncClient(timeout=60) as client:
            with image_path.open("rb") as f:
                resp = await client.post(f"{COMFY}/upload/image",
                    files={"image": (image_path.name, f, "application/octet-stream")},
                    data={"overwrite": "true"})
            resp.raise_for_status()
            upload_data = resp.json()
            uploaded = "/".join(x for x in [upload_data.get("subfolder", ""), upload_data.get("name", image_path.name)] if x)
            workflow = json.loads(WORKFLOW_FILE.read_text())
            workflow = patch_workflow(workflow, uploaded, prompt)
            resp = await client.post(f"{COMFY}/prompt", json={"prompt": workflow})
            resp.raise_for_status()
            prompt_id = resp.json()["prompt_id"]
            jobs[job_id]["provider_job_id"] = prompt_id
            for _ in range(180):
                await asyncio.sleep(2)
                hist = await client.get(f"{COMFY}/history/{prompt_id}")
                hist.raise_for_status()
                record = hist.json().get(prompt_id)
                if record and record.get("outputs"):
                    candidates = []
                    for node_id, output in record["outputs"].items():
                        for key in ("videos", "gifs", "images"):
                            for item in output.get(key, []):
                                candidates.append((node_id, item))
                    if not candidates:
                        raise RuntimeError("Workflow completed but returned no media. Check its output node.")
                    chosen = next((x for x in candidates if x[0] == OUTPUT_NODE_ID), candidates[0])[1]
                    params = {"filename": chosen["filename"], "subfolder": chosen.get("subfolder", ""),
                              "type": chosen.get("type", "output")}
                    media = await client.get(f"{COMFY}/view", params=params)
                    media.raise_for_status()
                    ext = Path(chosen["filename"]).suffix or ".mp4"
                    target = OUTPUTS / f"{job_id}{ext}"
                    target.write_bytes(media.content)
                    jobs[job_id].update(status="completed", result_url=f"/api/result/{job_id}")
                    return
            raise RuntimeError("Generation timed out. Check ComfyUI and its queue.")
    except Exception as e:
        jobs[job_id].update(status="failed", error=str(e))

@app.get("/api/health")
def health():
    configured = bool(COMFY and WORKFLOW_FILE.exists() and IMAGE_NODE_ID and TEXT_NODE_ID)
    missing = []
    if not COMFY: missing.append("COMFYUI_URL is not set")
    if not WORKFLOW_FILE.exists(): missing.append(f"Workflow file not found: {WORKFLOW_FILE.name}")
    if not IMAGE_NODE_ID: missing.append("IMAGE_NODE_ID is not set")
    if not TEXT_NODE_ID: missing.append("TEXT_NODE_ID is not set")
    return {"ok": True, "inference_configured": configured,
            "engine": "ComfyUI" if COMFY else None,
            "message": "Video engine is ready." if configured else "Website is online; connect a ComfyUI video engine to generate videos.",
            "missing_configuration": missing}

@app.post("/api/generate")
async def generate(image: UploadFile = File(...), prompt: str = Form(...)):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(415, "Please upload an image file.")
    if not prompt.strip() or len(prompt) > 2000:
        raise HTTPException(400, "Prompt must be 1–2000 characters.")
    raw = await image.read()
    if len(raw) > MAX_MB * 1024 * 1024:
        raise HTTPException(413, f"Image exceeds {MAX_MB} MB.")
    suffix = Path(image.filename or "upload.png").suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        suffix = ".png"
    job_id = uuid.uuid4().hex
    path = INPUTS / f"{job_id}{suffix}"
    path.write_bytes(raw)
    jobs[job_id] = {"id": job_id, "status": "queued"}
    asyncio.create_task(run_job(job_id, path, prompt.strip()))
    return jobs[job_id]

@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    if job_id not in jobs: raise HTTPException(404, "Job not found.")
    return jobs[job_id]

@app.get("/api/result/{job_id}")
def result(job_id: str):
    matches = list(OUTPUTS.glob(job_id + ".*"))
    if not matches: raise HTTPException(404, "Result is not ready.")
    return FileResponse(matches[0], filename="openframe-video" + matches[0].suffix)

app.mount("/", StaticFiles(directory=BASE / "static", html=True), name="static")
