# OpenFrame on Render

The free web service uses one Uvicorn process. Build with `bash prepare.sh` and run `uvicorn studio:app --host 0.0.0.0 --port $PORT --no-access-log`. The build collects the original flat files into static/ and installs dependencies. Health path is /api/health. No API key required. Never enable paid inference fallback.

The initial Render build checks for four tracked files before falling back to release copies in OPENFRAME_SOURCE_0 through OPENFRAME_SOURCE_3. Once this commit lands and deploys, these fallbacks are unnecessary. Keep other duplicate Render services inactive to conserve shared hours.

The GPU belongs to the public Hugging Face Space zerogpu-aoti/wan2-2-fp8da-aoti-faster. Public quota, queue times and availability may change. The host processes the image and prompt and may retain data. Do not submit sensitive inputs. Job URLs are bearer links. Download results before expiry or service restart. Avoid request logs and analytics. Local checks cannot infer consent or age from pixels. Do not open this deployment to explicit imagery.

For a smoke test, select the sunset, describe movement, confirm the input policy and generate a two-second clip. Verify playback, download and history. Check an invalid image produces a validation error. Run pytest after installing requirements-dev.txt and building static assets.
