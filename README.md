# ComfyUI workflow setup

This folder intentionally does not ship model weights or a workflow tied to a specific third-party checkpoint.

Export your own ComfyUI workflow using **Save (API Format)** and place it here as `workflow_api.json`. Configure the image, text, and output node IDs in `.env`.

The adapter expects the image node to have `inputs.image` and the prompt node to have `inputs.text`. If your graph differs, modify `patch_workflow()` in `server.py`. Output discovery checks `videos`, `gifs`, and `images` fields in the ComfyUI history response.
