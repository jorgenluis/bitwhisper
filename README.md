# BitWhisper v3.0

**Interactive LSB Steganography Engine** — hide an arbitrary file inside a
PNG image, a WAV audio file, or a video, using classical Least Significant
Bit (LSB) substitution.

> **Educational and forensic use only.** This project exists to teach how
> LSB steganography works and how it can be detected. See
> [Ethical & Legal Notice](#ethical--legal-notice) before using it.

---

## Features

- **Image module** — hide any file (or another image) inside a PNG cover
  image, pixel-channel by pixel-channel.
- **Audio module** — hide any file inside an uncompressed WAV carrier
  (mono/stereo, 8-bit or 16-bit PCM).
- **Video module** — hide any file inside a video's pixel LSBs, frame by
  frame. Output is always re-encoded with a **lossless** codec (FFV1 →
  HuffYUV → raw YUV fallback) so the hidden bits survive, and the original
  **audio track is automatically remuxed back in** via a bundled,
  portable `ffmpeg` binary — using a pure stream copy, so the hidden video
  bits are never touched.
- **Capacity pre-flight scanner** — before any embedding run starts, the
  tool measures the carrier's exact capacity, compares it against your
  secret file's size, shows a usage report with a color-coded bar, and asks
  for confirmation — so you never wait through a slow run only to be told
  afterwards that the payload didn't fit.
- **Self-bootstrapping** — on first run, a dependency gate checks for
  Pillow, NumPy, OpenCV, and imageio-ffmpeg, and installs anything missing
  via `pip` automatically, with a themed boot sequence.
- Every function in the source is commented line-by-line, making the
  codebase itself a teaching artifact for how LSB steganography is
  implemented.

## Requirements

- Python 3.8+
- pip (used by the automatic dependency gate)

All Python-level dependencies (`Pillow`, `numpy`, `opencv-python`,
`imageio-ffmpeg`) are installed automatically on first run. You can also
install them up front:

```bash
pip install -r requirements.txt
```

## Usage

```bash
python3 bitwhisper.py
```

You'll see a themed boot sequence, followed by the main menu:

```
MAIN MENU :: SELECT ATTACK VECTOR
------------------------------------------------------------
    1)  ::  Image inside image  (covert visual channel)
    2)  ::  File inside image   (data exfiltration)
    3)  ::  File inside audio   (covert acoustic channel)
    4)  ::  File inside video   (covert visual-stream channel)
    5)  ::  End session and wipe traces
------------------------------------------------------------
```

Each module offers a **Hide** action and an **Extract** action. Before any
*Hide* operation runs, you'll see a capacity report like this:

```
------------------------------------------------------------
[CAPACITY SCAN] :: IMAGE CARRIER
    carrier capacity   :          3,750 bytes
    header overhead    :              4 bytes
    usable capacity    :          3,746 bytes
    secret file size   :          1,000 bytes
    [##########..............................]  26.7%
[!] Consider a larger carrier or smaller payload for stealth/performance.
------------------------------------------------------------
proceed_with_injection? [Y/n] >
```

### How much can I hide?

| Carrier | Available channels | Usable capacity |
|---|---|---|
| Image (PNG) | `width × height × 3` | `channels / 8 − 4` bytes |
| Audio (WAV) | `frames × channels` | `channels / 8 − 4` bytes |
| Video | `width × height × 3 × frames` | `channels / 8 − 4` bytes |

Reference points:

| Carrier | Spec | Usable capacity |
|---|---|---|
| Image | 1920×1080 PNG | ≈ 759 KB |
| Image | 3840×2160 PNG (4K) | ≈ 2.97 MB |
| Audio | stereo, 44.1 kHz, 60 s WAV | ≈ 646 KB |
| Video | 1280×720 @30fps, 10 s | ≈ 98.9 MB |

The in-app capacity scanner computes this exactly for your actual files, so
treat the table above as a rule of thumb, not a substitute for the scan.

## How it works

Every engine uses the same payload format:

```
[ 4-byte big-endian payload length ][ raw payload bytes ]
```

...flattened into a bit stream and written one bit at a time into the least
significant bit of each available "channel" (a color channel of a pixel, an
audio sample, or a color channel of a video-frame pixel), in sequential
order. Extraction reverses the process: read every channel's LSB, decode
the 4-byte header, and slice out exactly that many bytes.

## Documentation

A full user manual (LaTeX source, ready for Overleaf, plus a compiled PDF)
is available in [`docs/`](docs/), in both English and Spanish:

- [](docs/manual_en.tex)[`docs/manual_en.pdf`](docs/manual_en.pdf)
- [](docs/manual_es.tex) [`docs/manual_es.pdf`](docs/manual_es.pdf)

## Limitations

- **Carriers must stay lossless until extraction.** Re-compressing or
  re-encoding a stego file (uploading it to a platform that re-encodes
  images/video, converting a WAV to MP3, etc.) will destroy the hidden
  bits.
- **Video embedding is CPU-bound.** The reference implementation processes
  one color channel at a time in pure Python for clarity; very large
  payloads or long/high-resolution carriers can take several minutes.
- **No encryption.** The payload is hidden, not encrypted. For sensitive
  use cases, encrypt the file yourself before hiding it.

## Ethical & Legal Notice

Steganography is a legitimate, widely taught technique used in digital
watermarking, covert-channel research, copyright protection, and forensic
analysis. This tool is distributed strictly for **educational and
authorized-research purposes**. Do not use it to conceal illegal content,
exfiltrate data without authorization, or violate any applicable law,
regulation, or institutional policy. See [LICENSE](LICENSE) for the full
notice.

## Author

**Dr. Jorge Luis Zambrano Martinez, Ph.D.**

## License

Released under the [MIT License](LICENSE), with an additional educational/
authorized-use notice.
