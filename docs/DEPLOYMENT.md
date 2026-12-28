# Deployment

How SENTINEL is deployed today, what it costs to keep warm, and cheaper
options ranked from free upward. Prices were read on 2026-12-28 from the pages
linked below. Recheck them before acting; they change.

Every figure marked "estimate" is arithmetic on a list price, not a bill.

## Current setup, as the repository defines it

`Dockerfile` builds on `python:3.11-slim`, installs ffmpeg, `libgl1` and
`libglib2.0-0` for OpenCV, installs `requirements.txt`, copies the tree, runs as
a non-root `appuser`, and serves `uvicorn app:app` on `$PORT`. A `HEALTHCHECK`
hits `/health` every 30 seconds.

`cloudbuild.yaml` builds, tags the image twice (`$BUILD_ID` and `latest`),
pushes to Artifact Registry, and deploys to Cloud Run:

| Setting | Value in `cloudbuild.yaml` |
| --- | --- |
| Region | `asia-southeast1` |
| CPU | 2 |
| Memory | 2 GiB |
| Request timeout | 300 s |
| Access | `--allow-unauthenticated` |
| Min instances | not set, so Cloud Run's default of 0 applies |
| Max instances | not set, so Cloud Run's default of 100 applies |

A push to `main` fires a Cloud Build trigger that lives in the GCP project, not
in this repository. There is nothing here to disable it, so treat every merge to
`main` as a deploy unless that trigger is turned off.

### What it costs to keep an instance warm

The repository config does not set `--min-instances`, so nothing in this
repository keeps an instance warm. Whatever the live `sentinel` service is set
to was set outside this repository and cannot be read from here, so the table
below is what each setting would cost, not a statement about the running
service. Idle min instances are billed even when no request arrives, at
$0.0000025 per vCPU-second and per GiB-second
([Cloud Run pricing](https://cloud.google.com/run/pricing)). Check the current
value with `gcloud run services describe sentinel --region=asia-southeast1
--format='value(spec.template.metadata.annotations["autoscaling.knative.dev/minScale"])'`.

| Configuration | Monthly idle cost, estimate, before free tier |
| --- | --- |
| min instances 0 | $0 |
| 1 instance, 1 vCPU / 512 MiB | about $10 |
| 1 instance, 2 vCPU / 2 GiB | about $26 |
| 2 instances, 2 vCPU / 2 GiB | about $52 |

Billing is currently disabled on the project, so nothing is being charged. The
moment it is enabled, min instances start costing money whether or not anyone
uses the service.

Free tier per month on request-based billing: 180,000 vCPU-seconds, 360,000
GiB-seconds and 2,000,000 requests, at us-central1 rates. At 2 vCPU and 2 GiB
that is roughly 90,000 seconds of CPU time and 180,000 seconds of memory time,
so demo traffic that scales to zero stays inside the free tier.
`asia-southeast1` is priced differently from us-central1; the free allowance is
the published us-central1 figure.

## Cheaper options, ranked

### 1. Keep Cloud Run, scale to zero

The cheapest option is the one already in place, minus the warm instance. No
migration, no code change, no behaviour change beyond a cold start on the first
request after idle.

Add four lines to the deploy step in `cloudbuild.yaml`:

```yaml
      - '--min-instances=0'
      - '--max-instances=3'
      - '--cpu-throttling'
      - '--no-cpu-boost'
```

`--min-instances=0` is the saving. `--max-instances=3` caps the blast radius of
a traffic spike or an abusive caller on an unauthenticated service, which
matters more here than usual because every detection request calls a paid API.
`--cpu-throttling` is the default and is listed only to make it explicit that
CPU should not be allocated between requests.

This change is not applied in this pull request because `cloudbuild.yaml` has
uncommitted local edits. Apply it by hand. Note that those local edits currently
go the other way: they set `--min-instances=2`, `--max-instances=5` and
`--timeout=3600`, which is about $52 a month of idle cost by the table above.

Also set an Artifact Registry cleanup policy. Every build pushes a new digest
and nothing deletes the old ones, while the always-free allowance is 0.5 GB
([Google always free](https://docs.cloud.google.com/free/docs/free-cloud-features)).

```bash
gcloud artifacts repositories set-cleanup-policies sentinel \
  --location=asia-southeast1 \
  --policy=- <<'EOF'
[
  {"name": "keep-recent", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 5}},
  {"name": "delete-old", "action": {"type": "Delete"}, "condition": {"olderThan": "30d"}}
]
EOF
```

### 2. Render free web service

The only free tier that will run the whole app from the existing `Dockerfile`.

- Create a web service from this repository, runtime Docker, instance type Free.
- Set the environment variables from `.env.example`. At minimum
  `TELEGRAM_TOKEN`, `OPENAI_API_KEY` and `GEMINI_API_KEY`.
- Leave the start command empty; the `Dockerfile` `CMD` already binds `$PORT`.
- Health check path `/health`.

Blockers to accept before you choose this: the free instance is 0.1 CPU and
512 MB with no persistent disk, it sleeps after 15 minutes idle and takes about
a minute to wake, and it is capped at 750 hours a month
([Render free tier](https://render.com/docs/free)). 512 MB is the real problem.
OpenCV, NumPy, Pillow and the Google SDKs are resident before a single frame is
decoded, so video analysis is likely to be killed. Text, prediction and OCR are
the paths with a chance of fitting. Nobody has measured the resident set here,
so treat "it fits" as unproven until someone does.

### 3. Vercel Hobby, for the text and prediction routes only

Vercel Hobby supports Python 3.12 functions at 2 GB and 1 vCPU with a 300 second
limit, WebSockets are generally available, and the free allowance is 4 active
CPU-hours, 360 GB-hours, 1,000,000 invocations and 100 GB transfer
([Hobby plan](https://vercel.com/docs/plans/hobby),
[limits](https://vercel.com/docs/limits),
[function limitations](https://vercel.com/docs/functions/limitations)).

Blockers for this app as it stands:

- No ffmpeg and no Tesseract binary, so audio conversion, video frame
  extraction and the OCR fallback do not work.
- The request body limit is 4.5 MB, which rules out video and most audio
  uploads.
- The bundle limit is 500 MB. `opencv-python-headless`, NumPy, Pillow and the
  Google, Deepgram, ElevenLabs, Firecrawl and ClickHouse clients together are
  close to that line. Not measured.
- Vercel's terms have historically restricted Hobby to non-commercial use. The
  pages read above do not confirm it either way, so check the terms before any
  commercial use.

Splitting the text and prediction routes out would mean a second deployment
target and two copies of `config.py` behaviour to keep in step. It is cheaper in
dollars and more expensive in maintenance.

### 4. Static dashboard only

`static/index.html` is one 136 KB file with no build step, so it fits
Cloudflare Pages (500 builds a month, 20,000 files, 25 MiB per asset,
[Pages limits](https://developers.cloudflare.com/pages/platform/limits/)),
GitHub Pages, or a Hugging Face static Space
([Spaces overview](https://huggingface.co/docs/hub/spaces-overview)).

This hosts the interface and nothing else. The page calls same-origin paths, so
it would need those rewritten to an absolute API origin, and the API still has
to live somewhere. Useful only as a front end in front of option 1.

### Options that do not fit

- **Cloudflare Workers free**: 10 ms CPU per request
  ([Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/)).
  Every detection request waits on a model for seconds. No.
- **Hugging Face Docker or Gradio Spaces**: creating either needs a PRO or Team
  plan. Only static Spaces are free.
- **Supabase free** as a ClickHouse replacement: it pauses after a week of
  inactivity ([Supabase pricing](https://supabase.com/pricing)). Telemetry is
  already optional and skipped when `CLICKHOUSE_HOST` is empty, so the cheapest
  answer for telemetry is to leave it unset.

### Model cost

The Gemini free tier covers the current Flash and Flash-Lite models and the Live
API models, rate limited
([Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)).
`GEMINI_MODEL` defaults to `gemini-2.5-flash`, which keeps the detection path on
the free tier at low volume. Paid Gemini 3.x Flash prices double on 2027-01-01.
The $300 Cloud trial credit does not pay for AI Studio usage.

## Applied in this pull request

- `.dockerignore`, mirroring `.gcloudignore`. Before this, `COPY . .` pulled
  `.git`, `.venv`, `tests/`, `docs/`, `.claude/` and any local `research/`
  output into the image. A local `docker build` now sends the same context
  Cloud Build does. Image size was not measured; Docker is not installed on the
  machine this was prepared on.

Not applied, because the file has uncommitted local edits: the
`cloudbuild.yaml` flags in option 1. That is the single highest-value change in
this document.

## Measuring before you claim a win

No number below has been measured. Each line is the change and the measurement
that would confirm it.

| Change | How to confirm it |
| --- | --- |
| Smaller image from a multi-stage build | `docker build -t sentinel . && docker image inspect sentinel --format '{{.Size}}'` before and after |
| Faster cold start | `gcloud run services describe sentinel --format='value(status.latestReadyRevisionName)'`, then the `run.googleapis.com/container/startup_latencies` metric across revisions |
| Lazy imports of the media modules | Time `python -c "import app"` with and without the change; `app.py` imports OpenCV and the Google SDKs at module scope today |
| Dropping an unused dependency | `pip install pipdeptree && pipdeptree --warn silence`, then remove and run `bash scripts/check.sh` |
| Cache headers on the dashboard shell | `curl -o /dev/null -w '%{time_total}\n'` against `/` on a warm instance, repeated |
| Lower memory, for example 1 GiB | Deploy to a second revision with `--memory=1Gi`, drive a video upload, and watch `run.googleapis.com/container/memory/utilizations` for an OOM kill |

`verify_hackathon.py` asserts that the `Dockerfile` installs ffmpeg, uses Python
3.11 and sets `PORT=8080`. A multi-stage rewrite must keep all three or
`bash scripts/check.sh` fails.
