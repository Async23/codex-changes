#!/usr/bin/env python3
"""Generate synthetic screenshots (dark/light SVG), README GIF, and 1080p MP4 video.

Runs codex-changes --demo inside a dedicated, isolated background tmux server
so personal terminal sessions, desktop windows, and real Codex history are never touched.
"""

from __future__ import annotations

import importlib.util
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DOCS_MEDIA = ROOT / "docs" / "media"
DIST_MEDIA = ROOT / "dist" / "media"
PREVIEW_SVG = ROOT / "docs" / "preview.svg"

COLS = 148
ROWS = 32
SGR = re.compile(r"\x1b\[[0-9;:]*m")


def load_renderer():
    spec = importlib.util.spec_from_file_location("render_preview", ROOT / "scripts" / "render-preview.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


RENDERER = load_renderer()


def run_cmd(cmd: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        capture_output=capture,
        cwd=str(ROOT),
    )


def ensure_binary() -> Path:
    binary = ROOT / "dist" / "codex-changes"
    binary.parent.mkdir(parents=True, exist_ok=True)
    run_cmd(["go", "build", "-trimpath", "-o", str(binary), "./cmd/codex-changes"])
    return binary


class IsolatedTmux:
    def __init__(self, cols: int = COLS, rows: int = ROWS):
        self.socket = f"codex-changes-media-{os.getpid()}"
        self.cols = cols
        self.rows = rows

    def _tmux(self, *args: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
        return run_cmd(["tmux", "-L", self.socket, "-f", "/dev/null", *args], check=check, capture=capture)

    def start(self, session: str, cmd: list[str]) -> str:
        quoted = " ".join(shlex.quote(c) for c in cmd)
        self._tmux(
            "new-session",
            "-d",
            "-s",
            session,
            "-x",
            str(self.cols),
            "-y",
            str(self.rows),
            f"TERM=xterm-256color COLORTERM=truecolor {quoted}",
        )
        return f"{session}:0.0"

    def send(self, target: str, *keys: str, delay: float = 0.25) -> None:
        for key in keys:
            self._tmux("send-keys", "-t", target, key)
            time.sleep(delay)

    def send_literal(self, target: str, text: str, delay: float = 0.2) -> None:
        self._tmux("send-keys", "-t", target, "-l", text)
        time.sleep(delay)

    def capture(self, target: str) -> str:
        return self._tmux("capture-pane", "-peN", "-t", target, capture=True).stdout

    def wait_for(self, target: str, needle: str, timeout: float = 6.0) -> str:
        deadline = time.monotonic() + timeout
        last = ""
        while time.monotonic() < deadline:
            last = self.capture(target)
            plain = SGR.sub("", last)
            if needle in plain:
                time.sleep(0.18)
                return self.capture(target)
            time.sleep(0.08)
        raise RuntimeError(f"Timed out waiting for {needle!r} in pane {target}.\nLast plain capture:\n{SGR.sub('', last)}")

    def detect_theme(self, ansi_text: str) -> str:
        # Light theme uses warm paper background #faf4ed (250;244;237)
        if "48;2;250;244;237" in ansi_text or "48:2:250:244:237" in ansi_text or "48:2::250:244:237" in ansi_text:
            return "light"
        return "dark"

    def set_theme(self, target: str, desired: str) -> str:
        for _ in range(4):
            cap = self.capture(target)
            if self.detect_theme(cap) == desired:
                return cap
            self.send(target, "t", delay=0.25)
        raise RuntimeError(f"Failed to switch theme to {desired}")

    def go_to_level(self, target: str, marker: str, key: str = "h", max_steps: int = 8) -> str:
        for _ in range(max_steps):
            cap = self.capture(target)
            if marker in SGR.sub("", cap):
                return cap
            self.send(target, key, delay=0.25)
        raise RuntimeError(f"Failed to reach {marker!r} using key {key!r}.\nLast screen:\n{SGR.sub('', self.capture(target))}")

    def kill_session(self, session: str) -> None:
        self._tmux("kill-session", "-t", session, check=False)

    def close(self) -> None:
        self._tmux("kill-server", check=False)


def save_svg(ansi: str, path: Path, *, theme: str, badge: str = "") -> None:
    svg = RENDERER.render_svg(ansi, theme=theme, badge=badge)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def capture_dual_theme_shots(tm: IsolatedTmux, binary: Path) -> None:
    # 1. Word-level & syntax-highlighted diff (overview.svg)
    pane = tm.start("shot-diff", [str(binary), "--demo", "--thread", "demo-diff", "--file", "overview.svg"])
    tm.wait_for(pane, "diagram-labels")
    dark_cap = tm.set_theme(pane, "dark")
    save_svg(dark_cap, DOCS_MEDIA / "diff-dark.svg", theme="dark")
    light_cap = tm.set_theme(pane, "light")
    save_svg(light_cap, DOCS_MEDIA / "diff-light.svg", theme="light")
    # Keep docs/preview.svg synced to light hero
    save_svg(light_cap, PREVIEW_SVG, theme="light")
    tm.kill_session("shot-diff")

    # 2. Multi-project & Miller columns overview with sub-agent aggregation (demo-camera)
    pane = tm.start("shot-miller", [str(binary), "--demo", "--thread", "demo-camera"])
    tm.wait_for(pane, "差异块")
    tm.send(pane, "s", delay=0.3)
    tm.wait_for(pane, "项目 3")
    dark_cap = tm.set_theme(pane, "dark")
    save_svg(dark_cap, DOCS_MEDIA / "miller-dark.svg", theme="dark")
    light_cap = tm.set_theme(pane, "light")
    save_svg(light_cap, DOCS_MEDIA / "miller-light.svg", theme="light")
    tm.kill_session("shot-miller")

    # 3. Continuous multi-turn timeline + side-by-side diff (demo-camera, 读出时间.md)
    pane = tm.start("shot-timeline", [str(binary), "--demo", "--thread", "demo-camera", "--file", "读出时间.md"])
    tm.wait_for(pane, "差异块")
    tm.send(pane, "c", "v", delay=0.3)
    tm.wait_for(pane, "并排")
    dark_cap = tm.set_theme(pane, "dark")
    save_svg(dark_cap, DOCS_MEDIA / "timeline-split-dark.svg", theme="dark")
    light_cap = tm.set_theme(pane, "light")
    save_svg(light_cap, DOCS_MEDIA / "timeline-split-light.svg", theme="light")
    tm.kill_session("shot-timeline")

    # 4. Sort overlay menu + adaptive Miller columns (demo-diff -> directory level -> press ',')
    pane = tm.start("shot-menu", [str(binary), "--demo", "--thread", "demo-diff", "--file", "src/export.ts"])
    tm.wait_for(pane, "exportDiagram")
    tm.go_to_level(pane, "▸ 目录", "h")
    tm.set_theme(pane, "dark")
    tm.send(pane, ",", delay=0.3)
    tm.wait_for(pane, "排序")
    save_svg(tm.capture(pane), DOCS_MEDIA / "menu-dark.svg", theme="dark")
    tm.send(pane, "Escape", delay=0.25)
    tm.set_theme(pane, "light")
    tm.send(pane, ",", delay=0.3)
    tm.wait_for(pane, "排序")
    save_svg(tm.capture(pane), DOCS_MEDIA / "menu-light.svg", theme="light")
    tm.kill_session("shot-menu")


def capture_storyboard_frames(tm: IsolatedTmux, binary: Path, workdir: Path) -> list[tuple[Path, float]]:
    """Capture an end-to-end interactive walkthrough and return [(png_path, duration_sec), ...]."""
    steps: list[tuple[str, str, str, float]] = []

    def snap(ansi: str, theme: str, badge: str, duration: float) -> None:
        steps.append((ansi, theme, badge, duration))

    # Act 1: Multi-project & Miller columns walkthrough on demo-camera (Dark theme)
    pane = tm.start("demo-walk-1", [str(binary), "--demo", "--thread", "demo-camera"])
    tm.wait_for(pane, "差异块")
    tm.set_theme(pane, "dark")
    # Jump to project/session picker to show multi-project overview
    tm.send(pane, "s", delay=0.3)
    tm.wait_for(pane, "项目 3")
    snap(tm.capture(pane), "dark", "s · Multi-project & session browser (no Git required)", 1.9)

    # Switch to project column and preview diagram project
    tm.go_to_level(pane, "▸ 项目", "h")
    tm.send(pane, "k", delay=0.3)
    tm.wait_for(pane, "图表排版与导出设置")
    snap(tm.capture(pane), "dark", "j / k · Auto-preview projects & sessions", 1.5)

    # Return to camera project and drill down to directory column
    tm.send(pane, "j", delay=0.25)
    tm.go_to_level(pane, "▸ 目录", "l")
    tm.wait_for(pane, "notes")
    snap(tm.capture(pane), "dark", "l · Directory tree (with sub-agent edits)", 1.7)

    # Move to notes directory -> enter file column
    tm.send(pane, "j", delay=0.25)
    tm.wait_for(pane, "读出时间.md")
    tm.go_to_level(pane, "▸ 改动文件", "l")
    tm.wait_for(pane, "修改记录 2")
    snap(tm.capture(pane), "dark", "j / l · Miller columns across edits", 1.5)

    # Drill into hunk diff
    tm.go_to_level(pane, "▸ 差异块", "l")
    tm.wait_for(pane, "引用来源")
    snap(tm.capture(pane), "dark", "l · Word-level file diff", 1.7)

    # Toggle continuous timeline
    tm.send(pane, "c", delay=0.3)
    tm.wait_for(pane, "连续")
    snap(tm.capture(pane), "dark", "c · Continuous multi-turn file timeline", 2.0)

    # Toggle side-by-side diff
    tm.send(pane, "v", delay=0.3)
    tm.wait_for(pane, "并排")
    snap(tm.capture(pane), "dark", "v · Side-by-side diff view", 2.1)
    tm.kill_session("demo-walk-1")

    # Act 2: Syntax & word-level diff on demo-diff (SVG + TypeScript + overlays + light theme)
    pane = tm.start("demo-walk-2", [str(binary), "--demo", "--thread", "demo-diff", "--file", "overview.svg"])
    tm.wait_for(pane, "diagram-labels")
    tm.set_theme(pane, "dark")
    snap(tm.capture(pane), "dark", "Syntax + word-level diff (overview.svg)", 2.1)

    # Step back to directory level (docs / export / src) -> jump to src -> export.ts diff
    tm.go_to_level(pane, "▸ 目录", "h")
    tm.send(pane, "j", "j", delay=0.25)
    tm.go_to_level(pane, "▸ 差异块", "l")
    tm.wait_for(pane, "exportDiagram")
    snap(tm.capture(pane), "dark", "h / l · Inspect src/export.ts", 1.8)

    # Side-by-side on TypeScript
    tm.send(pane, "v", delay=0.3)
    tm.wait_for(pane, "并排")
    snap(tm.capture(pane), "dark", "v · Side-by-side TypeScript diff", 1.8)
    tm.send(pane, "v", delay=0.25)

    # Step back to directory level and open sort / metadata overlay menus
    tm.go_to_level(pane, "▸ 目录", "h")
    tm.send(pane, ",", delay=0.3)
    tm.wait_for(pane, "排序")
    snap(tm.capture(pane), "dark", ", · Per-level sort overlay menu", 1.8)
    tm.send(pane, "Escape", delay=0.25)

    tm.send(pane, "m", delay=0.3)
    tm.wait_for(pane, "行信息")
    snap(tm.capture(pane), "dark", "m · Line metadata menu", 1.6)
    tm.send(pane, "Escape", delay=0.25)

    # Switch to light warm-paper theme on overview.svg
    tm.kill_session("demo-walk-2")
    pane = tm.start("demo-walk-3", [str(binary), "--demo", "--thread", "demo-diff", "--file", "overview.svg"])
    tm.wait_for(pane, "diagram-labels")
    light_cap = tm.set_theme(pane, "light")
    snap(light_cap, "light", "t · Light / Dark / Auto theme toggle", 2.3)
    tm.kill_session("demo-walk-3")

    frames: list[tuple[Path, float]] = []
    for idx, (ansi, theme, badge, dur) in enumerate(steps, start=1):
        svg_path = workdir / f"frame_{idx:02d}.svg"
        png_path = workdir / f"frame_{idx:02d}.png"
        save_svg(ansi, svg_path, theme=theme, badge=badge)
        # Render crisp 1600px wide PNG via rsvg-convert
        run_cmd(["rsvg-convert", "-w", "1600", "-o", str(png_path), str(svg_path)])
        frames.append((png_path, dur))
    return frames


def render_gif_and_mp4(frames: list[tuple[Path, float]], workdir: Path) -> tuple[Path, Path]:
    concat_file = workdir / "frames.txt"
    lines: list[str] = []
    for png, dur in frames:
        lines.append(f"file '{png}'")
        lines.append(f"duration {dur:.2f}")
    # Repeat final frame per ffmpeg concat demuxer requirement
    lines.append(f"file '{frames[-1][0]}'")
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 1. High-clarity MP4 (even dimensions, yuv420p for universal player/Twitter/Reddit compatibility)
    DIST_MEDIA.mkdir(parents=True, exist_ok=True)
    mp4_path = DIST_MEDIA / "codex-changes-demo.mp4"
    run_cmd([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-vf", "scale=1600:-2:flags=lanczos,pad=ceil(iw/2)*2:ceil(ih/2)*2,fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-movflags", "+faststart",
        str(mp4_path),
    ])

    # 2. Compact, sharp variable-delay GIF for GitHub README (13 keyframes via ImageMagick)
    DOCS_MEDIA.mkdir(parents=True, exist_ok=True)
    gif_path = DOCS_MEDIA / "demo.gif"
    magick_cmd = ["magick", "-dispose", "None"]
    for png, dur in frames:
        ticks = max(10, int(round(dur * 100)))
        magick_cmd.extend(["-delay", str(ticks), str(png)])
    magick_cmd.extend([
        "-resize", "1200x",
        "-layers", "OptimizeTransparency",
        "-layers", "Optimize",
        "-loop", "0",
        str(gif_path),
    ])
    run_cmd(magick_cmd)
    return gif_path, mp4_path


def main() -> None:
    for tool in ("tmux", "rsvg-convert", "ffmpeg", "magick", "go"):
        if not shutil.which(tool):
            raise SystemExit(f"missing required tool: {tool}")

    binary = ensure_binary()
    tm = IsolatedTmux()
    workdir = Path(tempfile.mkdtemp(prefix="codex-changes-media-"))
    try:
        print("Capturing dual-theme static SVGs...")
        capture_dual_theme_shots(tm, binary)
        print("Capturing interactive walkthrough frames...")
        frames = capture_storyboard_frames(tm, binary, workdir)
        print(f"Rendering GIF and MP4 from {len(frames)} frames...")
        gif_path, mp4_path = render_gif_and_mp4(frames, workdir)

        # Also export QA PNGs of the 4 light/dark static SVGs into dist/media/qa for visual inspection
        qa_dir = DIST_MEDIA / "qa"
        qa_dir.mkdir(parents=True, exist_ok=True)
        for svg in sorted(DOCS_MEDIA.glob("*.svg")):
            run_cmd(["rsvg-convert", "-w", "1400", "-o", str(qa_dir / f"{svg.stem}.png"), str(svg)])

        print("\nGenerated assets:")
        for p in sorted(DOCS_MEDIA.iterdir()):
            print(f"  {p.relative_to(ROOT)} ({p.stat().st_size / 1024:.1f} KB)")
        print(f"  {mp4_path.relative_to(ROOT)} ({mp4_path.stat().st_size / 1024:.1f} KB)")
    finally:
        tm.close()
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
