"""Render a bright, female-narrated, Problem-to-Solution product-demo MP4 for karya."""

from __future__ import annotations

import base64
import html
import subprocess
import tempfile
from pathlib import Path

from gtts import gTTS
import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
WIDTH, HEIGHT = 1280, 720
FPS = 15


def _screenshot_url(url: str, out_png: Path) -> np.ndarray:
    subprocess.run(
        [
            CHROME,
            "--headless",
            "--disable-gpu",
            f"--window-size={WIDTH},{HEIGHT}",
            "--hide-scrollbars",
            f"--screenshot={out_png}",
            url,
        ],
        capture_output=True,
        check=True,
    )
    img = Image.open(out_png).convert("RGB").resize((WIDTH, HEIGHT))
    return np.asarray(img, dtype=np.uint8)


def _synth_audio_wav(text: str, out_wav: Path, ffmpeg: str) -> float:
    mp3_path = out_wav.with_suffix(".mp3")
    gTTS(text=text, lang="en", tld="com", slow=False).save(str(mp3_path))
    subprocess.run(
        [
            ffmpeg, "-y", "-i", str(mp3_path),
            "-af", "atempo=1.10",
            "-ar", "44100", "-ac", "2", str(out_wav),
        ],
        capture_output=True,
        check=True,
    )
    probe = subprocess.run(
        [ffmpeg, "-i", str(out_wav)],
        capture_output=True,
        text=True,
    )
    for line in probe.stderr.splitlines():
        if "Duration:" in line:
            ts = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = ts.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 6.0


def _problem_solution_html(caption: str) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; width: 1280px; height: 720px; padding: 28px 36px;
    background: #f6f4ef; color: #1c1917;
    font-family: "Segoe UI", system-ui, sans-serif;
    display: flex; flex-direction: column; justify-content: space-between; gap: 18px;
  }}
  .hdr {{ border-bottom: 2px solid #1c1917; padding-bottom: 10px; display:flex; justify-content:space-between; align-items:baseline; }}
  h1 {{ margin: 0; font-size: 32px; letter-spacing: -0.02em; }}
  .sub {{ color: #0f766e; font-weight: 700; font-size: 16px; }}
  .grid {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }}
  .card {{
    background: #fff; border: 1px solid #ddd6ca; border-radius: 12px;
    padding: 24px 26px; display: flex; flex-direction: column; gap: 12px;
  }}
  .card.prob {{ border-top: 6px solid #b91c1c; }}
  .card.sol {{ border-top: 6px solid #0f766e; }}
  .card h2 {{ margin: 0; font-size: 22px; }}
  .prob h2 {{ color: #b91c1c; }}
  .sol h2 {{ color: #0f766e; }}
  li {{ font-size: 16.5px; line-height: 1.55; margin-bottom: 10px; }}
  ul {{ margin: 0; padding-left: 20px; }}
  .cap {{
    background: #0f766e; color: #ffffff;
    padding: 13px 22px; border-radius: 8px;
    font-size: 17px; font-weight: 600;
  }}
</style></head>
<body>
  <div class="hdr">
    <h1>karya — Automated Coding Benchmark Factory</h1>
    <span class="sub">Team Vimarsha · Harbor v0.25.x</span>
  </div>
  <div class="grid">
    <div class="card prob">
      <h2>The Problem</h2>
      <ul>
        <li><strong>Slow &amp; Manual:</strong> Creating real software engineering tests for AI models takes weeks of expert time.</li>
        <li><strong>Unreliable AI Generators:</strong> Prompt-only tools often invent broken code, leak answers, or pass buggy solutions.</li>
        <li><strong>Environment Drift:</strong> Missing container pins cause benchmarks to crash during grading.</li>
      </ul>
    </div>
    <div class="card sol">
      <h2>How karya Solves It</h2>
      <ul>
        <li><strong>Reads Real Codebases:</strong> Parses Python ASTs and locks an exact Git commit (<code>pallets/click</code> v8.1.8).</li>
        <li><strong>Builds Complete Tasks:</strong> Generates 5 distinct feature challenges with hidden tests and Dockerfiles.</li>
        <li><strong>Proves Quality Automatically:</strong> Every task must fail baseline (<code>0.0</code>), pass oracle (<code>1.0</code>), and catch injected bugs.</li>
      </ul>
    </div>
  </div>
  <div class="cap">{html.escape(caption)}</div>
</body></html>"""


def _terminal_html(label: str, lines_html: str, caption: str) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; width: 1280px; height: 720px; padding: 24px 28px;
    background: #111110; color: #e7e5e4;
    font-family: Consolas, "Cascadia Code", monospace;
    display: flex; flex-direction: column; gap: 14px;
  }}
  .win {{
    flex: 1; display: flex; flex-direction: column; overflow: hidden;
    border: 1px solid #292524; border-radius: 10px; background: #18181b;
  }}
  .bar {{
    display: flex; justify-content: space-between; align-items: center;
    background: #1c1917; border-bottom: 1px solid #292524;
    padding: 9px 18px; font-size: 13px; color: #a8a29e;
  }}
  .dots {{ display: flex; gap: 7px; }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; background: #44403c; }}
  .term {{
    flex: 1; padding: 22px 26px;
    font-size: 15.5px; line-height: 1.58; white-space: pre-wrap; overflow: hidden;
  }}
  .cap {{
    background: #0f766e; color: #ffffff;
    font-family: "Segoe UI", system-ui, sans-serif;
    padding: 13px 22px; border-radius: 8px;
    font-size: 17px; font-weight: 600;
  }}
  .cmd {{ color: #5eead4; font-weight: 700; }}
  .ok {{ color: #4ade80; font-weight: 700; }}
  .dim {{ color: #a8a29e; }}
  .hdr {{ color: #fbbf24; font-weight: 700; }}
</style></head>
<body>
  <div class="win">
    <div class="bar">
      <div class="dots"><span class="dot"></span><span class="dot"></span><span class="dot"></span></div>
      <span>{html.escape(label)}</span>
      <span>karya v0.1.0</span>
    </div>
    <div class="term">{lines_html}</div>
  </div>
  <div class="cap">{html.escape(caption)}</div>
</body></html>"""


def _code_split_html(
    left_title: str, left_code: str, right_title: str, right_code: str, caption: str
) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; width: 1280px; height: 720px; padding: 22px 24px;
    background: #111110; color: #e7e5e4;
    font-family: Consolas, monospace;
    display: flex; flex-direction: column; gap: 14px;
  }}
  .grid {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 16px; overflow: hidden; }}
  .pane {{
    display: flex; flex-direction: column;
    border: 1px solid #292524; border-radius: 10px; overflow: hidden; background: #18181b;
  }}
  .pane-h {{
    background: #1c1917; padding: 9px 16px; font-size: 13px; color: #5eead4;
    border-bottom: 1px solid #292524; font-weight: 700;
  }}
  pre {{
    margin: 0; padding: 14px 16px; font-size: 12.5px; line-height: 1.48;
    white-space: pre-wrap; color: #e7e5e4; overflow: hidden;
  }}
  .cap {{
    background: #0f766e; color: #ffffff;
    font-family: "Segoe UI", system-ui, sans-serif;
    padding: 13px 22px; border-radius: 8px;
    font-size: 17px; font-weight: 600;
  }}
</style></head>
<body>
  <div class="grid">
    <div class="pane">
      <div class="pane-h">{html.escape(left_title)}</div>
      <pre>{html.escape(left_code)}</pre>
    </div>
    <div class="pane">
      <div class="pane-h">{html.escape(right_title)}</div>
      <pre>{html.escape(right_code)}</pre>
    </div>
  </div>
  <div class="cap">{html.escape(caption)}</div>
</body></html>"""


def _add_caption_overlay(arr: np.ndarray, caption: str, tmp_dir: Path, idx: int) -> np.ndarray:
    png_in = tmp_dir / f"raw_{idx}.png"
    Image.fromarray(arr).save(png_in)
    b64 = base64.b64encode(png_in.read_bytes()).decode("ascii")
    html_doc = f"""<!DOCTYPE html><html><body style="margin:0;position:relative;width:1280px;height:720px;overflow:hidden;">
      <img src="data:image/png;base64,{b64}" style="width:1280px;height:720px;display:block;" />
      <div style="position:absolute;left:24px;right:24px;bottom:18px;background:#0f766e;color:#fff;
        font-family:'Segoe UI',sans-serif;padding:13px 22px;border-radius:8px;font-size:17px;font-weight:600;
        box-shadow:0 4px 14px rgba(0,0,0,0.25);">{html.escape(caption)}</div>
    </body></html>"""
    hf = tmp_dir / f"cap_overlay_{idx}.html"
    pf = tmp_dir / f"cap_overlay_{idx}.png"
    hf.write_text(html_doc, encoding="utf-8")
    return _screenshot_url(hf.as_uri(), pf)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out_mp4 = root / "docs" / "karya_demo.mp4"
    report_html = root / "output" / "report.html"

    sample_dir = root / "output" / "click-group-command-aliases"
    task_toml = (sample_dir / "task.toml").read_text(encoding="utf-8")
    solve_sh = (sample_dir / "solution" / "solve.sh").read_text(encoding="utf-8")[:1250]
    test_sh = (sample_dir / "tests" / "test.sh").read_text(encoding="utf-8")
    dockerfile = (sample_dir / "environment" / "Dockerfile").read_text(encoding="utf-8")

    scenes = [
        (
            "problem",
            "The Problem & Solution: Turning real open-source repositories into verified, leak-free AI coding benchmarks.",
            "How do we know if an AI coding model can actually build real software? Hand-crafting coding tests takes weeks, and prompt-only AI generators often invent broken code or leak answers. Karya solves this by automatically reading real repositories, building five distinct feature tasks, and proving every single one works in isolated containers.",
        ),
        (
            "term",
            "powershell — karya inspect",
            '<span class="cmd">$ karya inspect --repo .cache/click --slug pallets/click</span>\n'
            '{\n  "repo_slug": "pallets/click",\n'
            '  "base_commit": "934813e4d421071a1b3db3973c02fe2721359a6e",\n'
            '  "modules": 17,\n  "classes": 38,\n  "test_files": 20\n}',
            "Step 1 — AST & Baseline Lock: karya inspects pallets/click 8.1.8 and pins its exact 40-character commit.",
            "Let's see it in action. First, Karya analyzes the Python syntax tree of Pallets Click 8.1.8—seventeen modules and thirty-eight classes—and locks its exact forty-character baseline commit.",
        ),
        (
            "term",
            "powershell — karya run-all",
            '<span class="cmd">$ karya run-all --repo .cache/click --slug pallets/click --out output</span>\n'
            '<span class="ok">[PASS]</span> click-env-prefix-cascade:       nop=0.00  oracle=1.00  mutant=0.60  -&gt; output\\click-env-prefix-cascade\n'
            '<span class="ok">[PASS]</span> click-group-command-aliases:    nop=0.00  oracle=1.00  mutant=0.75  -&gt; output\\click-group-command-aliases\n'
            '<span class="ok">[PASS]</span> click-option-mutually-exclusive: nop=0.00  oracle=1.00  mutant=0.75  -&gt; output\\click-option-mutually-exclusive\n'
            '<span class="ok">[PASS]</span> click-json-help-formatter:      nop=0.00  oracle=1.00  mutant=0.50  -&gt; output\\click-json-help-formatter\n'
            '<span class="ok">[PASS]</span> click-result-structured-metrics: nop=0.00  oracle=1.00  mutant=0.67  -&gt; output\\click-result-structured-metrics\n\n'
            '<span class="hdr">Emitted: output/validation_report.json &amp; output/report.html (all_valid=true)</span>',
            "Step 2 — Synthesize & Prove: Generates 5 distinct feature tasks and verifies nop=0.00, oracle=1.00, and mutant kills.",
            "Next, one command generates five completely different feature tasks across separate subsystems. Karya tests each task three ways: the untouched codebase scores zero, the reference solution scores a perfect one, and deliberate bugs are caught by our test suite.",
        ),
        (
            "split",
            "output/click-group-command-aliases/task.toml",
            task_toml,
            "output/click-group-command-aliases/environment/Dockerfile",
            dockerfile,
            "Step 3 — Harbor v0.25.x Package: Pinned base_commit metadata and a reproducible Docker build.",
            "Every generated folder follows Harbor version 0.25's exact contract, pairing pinned metadata with a reproducible Dockerfile so any evaluator gets identical results.",
        ),
        (
            "split",
            "output/click-group-command-aliases/solution/solve.sh",
            solve_sh + "\n...",
            "output/click-group-command-aliases/tests/test.sh",
            test_sh,
            "Step 4 — Patch & Grader: solve.sh applies the git diff; test.sh checks regressions first and writes reward.txt.",
            "Inside each package, solve dot sh applies a clean git diff, while test dot sh runs all existing Click regression tests first and writes the final feature score into reward dot text.",
        ),
        (
            "report",
            "output/report.html",
            "Step 5 — Validation Explorer: Self-contained HTML audit of AST coverage, rewards, and mutant kills.",
            "Karya also generates an interactive HTML validation explorer, giving both engineers and reviewers an instant audit of every task and verification score.",
        ),
        (
            "term",
            "GitHub Actions — Harbor Docker CI",
            '<span class="cmd">$ pytest tests/test_karya.py -q</span>\n'
            '<span class="ok">1 passed in 0.05s</span>\n\n'
            '<span class="cmd">$ gh run view 47653437189 --json status,conclusion,url</span>\n'
            '{\n'
            '  "status": "completed",\n'
            '  "conclusion": "<span class="ok">success</span>",\n'
            '  "url": "https://github.com/Pushkar0997/karya/actions/runs/47653437189"\n'
            '}\n\n'
            '<span class="dim"># Verified harbor run -a nop and harbor run -a oracle in Linux Docker across all 5 tasks.</span>',
            "Step 6 — Cloud Docker CI: GitHub Actions verified harbor run -a nop and -a oracle across all 5 packages.",
            "Finally, our GitHub Actions pipeline runs Harbor nop and Harbor oracle inside real Linux Docker containers across all five tasks, passing end-to-end. That's Karya: fast, verifiable, and ready for real-world AI evaluation.",
        ),
    ]

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="karya-vid-bright-") as tmp:
        tmp_dir = Path(tmp)
        raw_mp4 = tmp_dir / "video_only.mp4"
        wav_files: list[Path] = []
        clips: list[tuple[np.ndarray, int]] = []

        for idx, sc in enumerate(scenes):
            wav_path = tmp_dir / f"narr_{idx}.wav"
            kind = sc[0]
            if kind == "problem":
                _, caption, speech = sc
                dur_sec = _synth_audio_wav(speech, wav_path, ffmpeg) + 0.9
                hf = tmp_dir / f"s_{idx}.html"
                pf = tmp_dir / f"s_{idx}.png"
                hf.write_text(_problem_solution_html(caption), encoding="utf-8")
                arr = _screenshot_url(hf.as_uri(), pf)
            elif kind == "term":
                _, label, body, caption, speech = sc
                dur_sec = _synth_audio_wav(speech, wav_path, ffmpeg) + 0.9
                hf = tmp_dir / f"s_{idx}.html"
                pf = tmp_dir / f"s_{idx}.png"
                hf.write_text(_terminal_html(label, body, caption), encoding="utf-8")
                arr = _screenshot_url(hf.as_uri(), pf)
            elif kind == "split":
                _, lt, lc, rt, rc, caption, speech = sc
                dur_sec = _synth_audio_wav(speech, wav_path, ffmpeg) + 0.9
                hf = tmp_dir / f"s_{idx}.html"
                pf = tmp_dir / f"s_{idx}.png"
                hf.write_text(_code_split_html(lt, lc, rt, rc, caption), encoding="utf-8")
                arr = _screenshot_url(hf.as_uri(), pf)
            else:
                _, _, caption, speech = sc
                dur_sec = _synth_audio_wav(speech, wav_path, ffmpeg) + 0.9
                pf = tmp_dir / f"s_{idx}.png"
                base_arr = _screenshot_url(report_html.as_uri(), pf)
                arr = _add_caption_overlay(base_arr, caption, tmp_dir, idx)

            wav_files.append(wav_path)
            clips.append((arr, max(1, int(round(dur_sec * FPS)))))

        writer = imageio.get_writer(
            str(raw_mp4), fps=FPS, codec="libx264", pixelformat="yuv420p", quality=7
        )
        try:
            for arr, nframes in clips:
                for _ in range(nframes):
                    writer.append_data(arr)
        finally:
            writer.close()

        concat_list = tmp_dir / "audio_list.txt"
        padded_wavs: list[str] = []
        for idx, ((_, nframes), wf_path) in enumerate(zip(clips, wav_files)):
            target_dur = nframes / float(FPS)
            pad_wav = tmp_dir / f"pad_{idx}.wav"
            subprocess.run(
                [
                    ffmpeg, "-y", "-i", str(wf_path),
                    "-af", f"apad=whole_dur={target_dur:.3f}",
                    "-ar", "44100", "-ac", "2", str(pad_wav),
                ],
                capture_output=True,
                check=True,
            )
            padded_wavs.append(f"file '{pad_wav.as_posix()}'")

        concat_list.write_text("\n".join(padded_wavs), encoding="utf-8")
        full_wav = tmp_dir / "full_audio.wav"
        subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(full_wav)],
            capture_output=True,
            check=True,
        )
        subprocess.run(
            [
                ffmpeg, "-y",
                "-i", str(raw_mp4),
                "-i", str(full_wav),
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k",
                "-shortest",
                str(out_mp4),
            ],
            capture_output=True,
            check=True,
        )

    print(f"Wrote bright female-narrated {out_mp4} ({out_mp4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
