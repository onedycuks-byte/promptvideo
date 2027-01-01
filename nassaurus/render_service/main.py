"""Render Workflows adapter for the isolated Nassaurus v24 GLB review render.

The task uses the existing v24 renderer without changing its engine or production
pipeline. It publishes the resulting review files as a GitHub Release asset so
the output remains downloadable after the ephemeral Render task exits.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone

from render import TaskContext, Workflows

ROOT = pathlib.Path(__file__).resolve().parents[2]
GLB_RELATIVE = pathlib.Path(
    "characters/nassaurus_rigged_v1/"
    "e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb"
)
EXPECTED_GLB_SHA256 = (
    "5a6d7c5b84e8432b3e99c0944b95fb9153383f5fc77349a5ea7ee983ad637e03"
)
RENDER_SCRIPT = ROOT / "nassaurus/renderer/v24/render_v24_silent.py"
CONTACT_SHEET_SCRIPT = ROOT / "nassaurus/qa/contact_sheet.py"
REPOSITORY = os.getenv("RENDER_OUTPUT_REPOSITORY", "onedycuks-byte/promptvideo")


def _run(command: list[str], *, cwd: pathlib.Path | None = None) -> None:
    subprocess.run(command, cwd=cwd, check=True, timeout=3600)


def _github_request(url: str, token: str, method: str, data: bytes | None = None,
                    content_type: str = "application/vnd.github+json") -> dict:
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": content_type,
            "User-Agent": "Nassaurus-Render-Workflow",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:2000]
        raise RuntimeError(f"GitHub API {exc.code}: {detail}") from exc
    return json.loads(body.decode("utf-8")) if body else {}


def _publish_release(mp4: pathlib.Path, contact_sheet: pathlib.Path,
                     token: str) -> dict:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tag = f"nassaurus-v24-render-{stamp}"
    owner, repo = REPOSITORY.split("/", 1)
    release = _github_request(
        f"https://api.github.com/repos/{owner}/{repo}/releases",
        token,
        "POST",
        json.dumps({
            "tag_name": tag,
            "name": f"Nassaurus v24 review render {stamp}",
            "body": (
                "Automated review output from the isolated Render Workflow. "
                "This is not a production publish and does not trigger Facebook."
            ),
            "draft": False,
            "prerelease": True,
        }).encode("utf-8"),
    )
    uploaded = []
    for path in (mp4, contact_sheet):
        url = (
            f"https://uploads.github.com/repos/{owner}/{repo}/releases/"
            f"{release['id']}/assets?name={path.name}"
        )
        request = urllib.request.Request(
            url,
            data=path.read_bytes(),
            method="POST",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": (
                    "video/mp4" if path.suffix == ".mp4" else "image/jpeg"
                ),
                "User-Agent": "Nassaurus-Render-Workflow",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                uploaded.append(json.loads(response.read().decode("utf-8")))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:2000]
            raise RuntimeError(f"GitHub asset upload {exc.code}: {detail}") from exc
    return {
        "release_url": release.get("html_url"),
        "tag": tag,
        "assets": [
            {"name": item.get("name"), "url": item.get("browser_download_url")}
            for item in uploaded
        ],
    }


def build_review_story(glb_uri: str) -> dict:
    """Small, deterministic 30-second review fixture using the uploaded GLB."""
    character = {
        "nama": "Nassaurus",
        "kulit": "#d49568",
        "model": "koko",
        "baju": "#f4f6f0",
        "aksen": "#2f8f6f",
        "bawahan": "#38506b",
        "peci": "#22262e",
        "wajah": {"mata": 1.12, "mulut": 0},
        "model3d": {
            "url": glb_uri,
            "height": 3.45,
            "animation_map": {
                "diam": "Idle",
                "jalan": "Walk",
                "lambai": "Wave",
                "lompat": "Jump",
                "menang": "Victory",
            },
        },
    }
    scenes = [
        ("diam", 6, "Halo, teman-teman! Kenalkan, aku Nassaurus!", "lambai"),
        ("jalan", 7, "Aku datang untuk menemani kalian dengan cerita-cerita seru!", None),
        ("lompat", 8, "Siap-siap ya! Banyak hal baru yang bisa kita pelajari!", None),
        ("menang", 9, "Yuk, ikuti petualanganku! Sampai bertemu lagi!", None),
    ]
    result_scenes = []
    for action, duration, line, extra in scenes:
        actor = {"id": "rian", "aksi": action, "dari": [0, 0], "ke": [0, -1]}
        if action == "diam":
            actor["dari"], actor["ke"] = [0, 2], [0, 2]
            actor["action_timeline"] = [
                {"waktu": 2, "aksi": extra, "transisi": 0.3}
            ]
        result_scenes.append({
            "lokasi": "kampung",
            "waktu": "sore",
            "tujuan": "masjid",
            "jarakTujuan": -28,
            "durasi": duration,
            "kamera": "ikuti_depan" if action != "lompat" else "reveal",
            "aktor": [actor],
            "teks": [{
                "mulai": 0.3,
                "selesai": duration - 0.2,
                "siapa": "Nassaurus",
                "isi": line,
            }],
        })
    return {"tokoh": {"rian": character}, "adegan": result_scenes}


app = Workflows()


@app.task(name="render_nassaurus_v24_review", timeout_seconds=3600, plan="4c-16g")
def render_nassaurus_v24_review(ctx: TaskContext) -> dict:
    """Render the review MP4 and publish it as a prerelease asset."""
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "GITHUB_TOKEN is not configured. Add a fine-grained GitHub token "
            "with Contents: read/write for this repository in the Render "
            "Workflow environment before starting a render."
        )

    glb = ROOT / GLB_RELATIVE
    if not glb.is_file():
        raise FileNotFoundError(f"Uploaded GLB is missing: {glb}")
    digest = hashlib.sha256(glb.read_bytes()).hexdigest()
    if digest != EXPECTED_GLB_SHA256:
        raise RuntimeError(f"GLB checksum mismatch: {digest}")

    if not RENDER_SCRIPT.is_file():
        raise FileNotFoundError(f"Original v24 renderer is missing: {RENDER_SCRIPT}")
    with tempfile.TemporaryDirectory(prefix="nassaurus-v24-") as tmp:
        temp = pathlib.Path(tmp)
        fixture = temp / "story.json"
        output = temp / "nassaurus-glb-v24.mp4"
        glb_uri = glb.resolve().as_uri()
        fixture.write_text(
            json.dumps(build_review_story(glb_uri), ensure_ascii=False),
            encoding="utf-8",
        )
        _run(["python", str(RENDER_SCRIPT), str(fixture), str(output)], cwd=ROOT)
        if not output.is_file() or output.stat().st_size < 100_000:
            raise RuntimeError("Renderer returned without a valid MP4 output")
        _run([
            "ffmpeg", "-y", "-i", str(output), "-vf",
            "fps=1,scale=480:-1,tile=3x4", "-frames:v", "1",
            str(temp / "contact-sheet.jpg"),
        ])
        contact_sheet = temp / "contact-sheet.jpg"
        if not contact_sheet.is_file():
            _run([
                "python", str(CONTACT_SHEET_SCRIPT), str(output),
                str(contact_sheet), "--fps", "1", "--columns", "3", "--rows", "4",
            ])
        result = _publish_release(output, contact_sheet, token)
        return {
            "status": "completed",
            "duration_seconds": 30,
            "mp4_bytes": output.stat().st_size,
            "mp4_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            "glb_sha256": digest,
            **result,
        }


if __name__ == "__main__":
    app.start()
