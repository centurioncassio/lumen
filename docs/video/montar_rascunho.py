"""Draft demo video: screen take + Windows synthetic narration + burned-in subtitles.

The synthetic voice is only a guide for timing; the final video uses a human narration.
Run docs/video/take_guia.py first, then (Windows, ffmpeg with libass on PATH):
    uv run python docs/video/montar_rascunho.py [take_dir]
Writes take_dir/rascunho.mp4 (default take_dir: dist/video).
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
TAKE_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/video")
VOICE = "Microsoft Maria Desktop"
VOICE_RATE = 1
LEAD_S = 0.3  # each line starts just after its segment cut

TTS_PS1 = """param($text, $out)
Add-Type -AssemblyName System.Speech
$t = New-Object System.Speech.Synthesis.SpeechSynthesizer
$t.SelectVoice('{voice}'); $t.Rate = {rate}
$t.SetOutputToWaveFile($out); $t.Speak($text); $t.Dispose()
"""


def run(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def duration(path: Path) -> float:
    out = run(
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    )
    return float(out)


def srt_time(seconds: float) -> str:
    ms = round(seconds * 1000)
    return f"{ms // 3_600_000:02}:{ms // 60_000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main() -> None:
    segments = json.loads((HERE / "narracao.json").read_text(encoding="utf-8"))["segments"]
    voice_dir = TAKE_DIR / "voz"
    voice_dir.mkdir(parents=True, exist_ok=True)
    script = voice_dir / "tts.ps1"
    script.write_text(TTS_PS1.format(voice=VOICE, rate=VOICE_RATE), encoding="utf-8-sig")

    starts, lines = [], []
    previous_end = 0.0
    for seg in segments:
        wav = voice_dir / f"{seg['id']}.wav"
        run(
            "powershell",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            seg["text"],
            str(wav.resolve()),
        )
        start = previous_end + LEAD_S
        spoken = duration(wav)
        if start + spoken > seg["end"]:
            print(
                f"warning: '{seg['id']}' speech ends at {start + spoken:.1f}s, after {seg['end']}s"
            )
        starts.append((wav, start))
        lines.append((start, min(start + spoken, seg["end"]), seg["text"]))
        previous_end = float(seg["end"])
    total = previous_end

    srt = TAKE_DIR / "legendas.srt"
    srt.write_text(
        "\n".join(
            f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(lines, 1)
        ),
        encoding="utf-8",
    )

    take = max(TAKE_DIR.glob("*.webm"), key=lambda p: p.stat().st_mtime)
    offset = float((TAKE_DIR / "take_offset.txt").read_text())
    inputs = [arg for wav, _ in starts for arg in ("-i", str(wav.resolve()))]
    delays = "".join(
        f"[{i + 1}:a]adelay={round(s * 1000)}:all=1[a{i}];" for i, (_, s) in enumerate(starts)
    )
    mix = "".join(f"[a{i}]" for i in range(len(starts)))
    style = (
        "FontName=Segoe UI,FontSize=17,PrimaryColour=&H00FFFFFF,BackColour=&H99000000,"
        "BorderStyle=4,Outline=0,Shadow=0,MarginV=22"
    )
    graph = (
        f"{delays}{mix}amix=inputs={len(starts)}:normalize=0[voice];"
        f"[0:v]subtitles=legendas.srt:force_style='{style}'[v]"
    )
    out = TAKE_DIR / "rascunho.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{offset:.3f}",
            "-t",
            f"{total:.3f}",
            "-i",
            take.name,
            *inputs,
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "[voice]",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            "-t",
            f"{total:.3f}",
            out.name,
        ],
        check=True,
        cwd=TAKE_DIR,
    )
    print(f"Draft saved to {out.resolve()} ({duration(out):.1f}s)")


if __name__ == "__main__":
    main()
