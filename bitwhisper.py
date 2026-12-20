#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  BitWhisper v3.0 :: Interactive LSB Steganography Engine
  FOR EDUCATIONAL AND FORENSIC PURPOSES ONLY
  Concealment modules: Image (PNG) + Audio (WAV) + Video (lossless)
================================================================================
"""

# Standard library import for filesystem checks (exists, path handling).
import os
# Standard library import to read CLI args / exit codes and write to stdout.
import sys
# Standard library import used to pack/unpack the 4-byte length header.
import struct
# Standard library import used for sleep() delays and timestamps in logs.
import time
# Standard library import used for the "glitch" terminal animation effect.
import random
# Standard library import used to read/write uncompressed WAV audio files.
import wave
# Standard library import used to introspect whether a module is importable
# without actually importing it (used by the dependency auto-installer).
import importlib.util
# Standard library import used to invoke "pip install" as a subprocess.
import subprocess


# ==============================================================================
# DEPENDENCY AUTO-INSTALLER (HACKER-STYLE PRE-FLIGHT CHECK)
# ==============================================================================
# This block runs BEFORE any third-party library is imported at module level,
# so the script can bootstrap a clean environment on first run. Each entry
# maps the name used by `import ...` to the name pip needs to install it,
# since they don't always match (e.g. `import cv2` but `pip install opencv-python`).

# List of (import_name, pip_package_name, human_label) tuples required to run.
REQUIRED_PACKAGES = [
    ("PIL", "Pillow", "Pillow (image I/O)"),
    ("numpy", "numpy", "NumPy (array/bit math)"),
    ("cv2", "opencv-python", "OpenCV (video frame I/O)"),
    # imageio-ffmpeg bundles a static ffmpeg binary, so we get audio-remuxing
    # for the video module without requiring the user to install ffmpeg
    # system-wide (no apt/brew/sudo needed on any platform).
    ("imageio_ffmpeg", "imageio-ffmpeg", "imageio-ffmpeg (bundled ffmpeg binary)"),
]


class DependencyGate:
    """Pre-flight dependency scanner/installer with hacker-terminal flavor text."""

    # ANSI color codes reused here so this class has zero dependency on TerminalFX,
    # since TerminalFX itself lives below and this gate must run before anything
    # else is guaranteed to be importable.
    _GREEN = '\033[92m'
    _DARK_GREEN = '\033[32m'
    _CYAN = '\033[96m'
    _RED = '\033[91m'
    _YELLOW = '\033[93m'
    _GRAY = '\033[90m'
    _BOLD = '\033[1m'
    _RESET = '\033[0m'

    @classmethod
    def _log(cls, tag, color, message):
        """Print one syslog-style boot line with a timestamp, matching the
        aesthetic of the rest of the program's TerminalFX.log() output."""
        # Capture the current wall-clock time as HH:MM:SS for the log prefix.
        timestamp = time.strftime("%H:%M:%S")
        # Build the colored "[tag] HH:MM:SS" prefix string.
        prefix = f"{color}[{tag}] {timestamp}{cls._RESET}"
        # Print the prefix followed by the actual message text.
        print(f"{prefix} {message}")

    @classmethod
    def _is_installed(cls, import_name: str) -> bool:
        """Return True if `import_name` can be imported without importing it,
        using importlib's spec finder (avoids side effects of a real import)."""
        try:
            # find_spec() returns None if the module cannot be located at all.
            return importlib.util.find_spec(import_name) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            # Some namespace/broken packages raise instead of returning None.
            return False

    @classmethod
    def _pip_install(cls, pip_name: str) -> bool:
        """Shell out to `pip install <pip_name>` for the current interpreter
        and report whether the install subprocess succeeded."""
        # Build the command using sys.executable so we install into the SAME
        # Python environment that is currently running this script.
        cmd = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", pip_name]
        try:
            # Run pip synchronously and capture output so failures can be shown.
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            # A zero return code means pip reported success.
            return result.returncode == 0
        except Exception:
            # Any subprocess-level failure (missing pip, timeout, etc.) counts as failed.
            return False

    @classmethod
    def ensure_all(cls):
        """Scan REQUIRED_PACKAGES, auto-install anything missing via pip, and
        abort with a clear error if something still can't be imported afterward."""
        # Print the hacker-style boot banner for the dependency scan phase.
        print(f"{cls._DARK_GREEN}{'─' * 74}{cls._RESET}")
        print(f"{cls._CYAN}{cls._BOLD}    [ DEPENDENCY GATE ]  ::  verifying runtime environment{cls._RESET}")
        print(f"{cls._DARK_GREEN}{'─' * 74}{cls._RESET}")

        # Track whether we had to install anything, purely for the closing log line.
        installed_anything = False

        # Walk every required (import_name, pip_name, label) triple in order.
        for import_name, pip_name, label in REQUIRED_PACKAGES:
            # First check if it is already importable; skip straight to OK if so.
            if cls._is_installed(import_name):
                cls._log("OK", cls._GREEN, f"{label:<28} :: already present")
                continue

            # Not installed yet: announce the gap before attempting a fix.
            cls._log("WARN", cls._YELLOW, f"{label:<28} :: MISSING — initiating pip bootstrap...")
            installed_anything = True

            # Attempt the actual installation via pip.
            success = cls._pip_install(pip_name)

            if success:
                # Confirm the package is now importable (pip can "succeed" yet
                # still leave an environment where the import fails, e.g. venv issues).
                if cls._is_installed(import_name):
                    cls._log("OK", cls._GREEN, f"{label:<28} :: installed + verified")
                else:
                    cls._log("ERR", cls._RED, f"{label:<28} :: pip reported success but import still fails")
                    cls._abort(label)
            else:
                # pip itself failed (network, permissions, package name typo, etc.)
                cls._log("ERR", cls._RED, f"{label:<28} :: automatic installation FAILED")
                cls._abort(label, pip_name)

        # Final status line once every package has been checked/fixed.
        if installed_anything:
            cls._log("OK", cls._GREEN, "Environment bootstrap complete. All modules online.")
        else:
            cls._log("OK", cls._GREEN, "Environment already satisfied. Skipping bootstrap.")
        print(f"{cls._DARK_GREEN}{'─' * 74}{cls._RESET}\n")

    @classmethod
    def _abort(cls, label, pip_name=None):
        """Print a final failure message and exit the process, since the rest
        of the program cannot run without this dependency."""
        hint = f" Try manually: pip install {pip_name}" if pip_name else ""
        cls._log("ERR", cls._RED, f"Cannot continue without {label}.{hint}")
        sys.exit(1)


# Run the dependency gate immediately, before importing PIL/numpy/cv2 below,
# so a fresh machine with none of these packages installs them automatically
# instead of crashing on the next import statement.
if __name__ == "__main__":
    DependencyGate.ensure_all()

# Third-party import for PNG image loading/saving (Pillow).
from PIL import Image
# Third-party import for fast vectorized bit/array math.
import numpy as np
# Third-party import for reading and writing video frames (OpenCV).
import cv2
# Third-party import exposing a bundled, portable ffmpeg binary path, used
# only to remux the original audio track back into the stego video.
import imageio_ffmpeg


# ==============================================================================
# TERMINAL UTILITIES (HACKER AESTHETICS)
# ==============================================================================

class TerminalFX:
    """Visual effects for cybersecurity-style terminal output."""

    # Dictionary mapping color alias names to ANSI escape sequences.
    COLORS = {
        'green': '\033[92m',
        'dark_green': '\033[32m',
        'cyan': '\033[96m',
        'red': '\033[91m',
        'yellow': '\033[93m',
        'magenta': '\033[95m',
        'white': '\033[97m',
        'gray': '\033[90m',
        'reset': '\033[0m',
        'bold': '\033[1m',
        'blink': '\033[5m',
    }

    @classmethod
    def c(cls, name):
        """Retrieve an ANSI color code by its alias name."""
        return cls.COLORS.get(name, '')

    @staticmethod
    def clear():
        """Wipe the terminal screen to simulate a clean console."""
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def typing(text, delay=0.015, color='green'):
        """Simulate a typewriter effect, printing one character at a time."""
        prefix = TerminalFX.c(color) + TerminalFX.c('bold')
        for char in text:
            sys.stdout.write(prefix + char + TerminalFX.c('reset'))
            sys.stdout.flush()
            time.sleep(delay)
        print()

    @staticmethod
    def glitch(text, times=3, color='green'):
        """Show a brief digital-glitch effect before revealing the final text."""
        garbage = '!@#$%^&*()_+-=[]{}|;:,.<>?/~`'
        for _ in range(times):
            tmp = ''.join(random.choice(garbage) if random.random() > 0.3 else c for c in text)
            sys.stdout.write('\r' + TerminalFX.c(color) + tmp + TerminalFX.c('reset'))
            sys.stdout.flush()
            time.sleep(0.08)
        sys.stdout.write('\r' + TerminalFX.c(color) + text + TerminalFX.c('reset') + '\n')
        sys.stdout.flush()

    @staticmethod
    def banner():
        """Render the BitWhisper ASCII banner and metadata header."""
        TerminalFX.clear()
        banner_ascii = f"""
{TerminalFX.c('dark_green')}        ██████╗ ██╗████████╗██╗    ██╗██╗  ██╗██╗███████╗██████╗ ███████╗██████╗
        ██╔══██╗██║╚══██╔══╝██║    ██║██║  ██║██║██╔════╝██╔══██╗██╔════╝██╔══██╗
        ██████╔╝██║   ██║   ██║ █╗ ██║███████║██║███████╗██████╔╝█████╗  ██████╔╝
        ██╔══██╗██║   ██║   ██║███╗██║██╔══██║██║╚════██║██╔═══╝ ██╔══╝  ██╔══██╗
        ██████╔╝██║   ██║   ╚███╔███╔╝██║  ██║██║███████║██║     ███████╗██║  ██║
        ╚═════╝ ╚═╝   ╚═╝    ╚══╝╚══╝ ╚═╝  ╚═╝╚═╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝
{TerminalFX.c('gray')}        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{TerminalFX.c('cyan')}        [ LSB-STEGANOGRAPHY MODULE  v3.0 ]  ::  {TerminalFX.c('yellow')}EDUCATIONAL USE ONLY{TerminalFX.c('cyan')}
{TerminalFX.c('cyan')}        [ AUTHOR ]  ::  {TerminalFX.c('yellow')}DR. JORGE LUIS ZAMBRANO MARTINEZ, PH.D.{TerminalFX.c('cyan')}
{TerminalFX.c('gray')}        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{TerminalFX.c('reset')}
        """
        print(banner_ascii)

    @staticmethod
    def separator(char='─', width=60, color='dark_green'):
        """Draw a horizontal rule across the terminal."""
        print(TerminalFX.c(color) + char * width + TerminalFX.c('reset'))

    @staticmethod
    def prompt():
        """Build the interactive shell prompt string."""
        return (
            TerminalFX.c('green') + TerminalFX.c('bold') + "bitwhisper@stego:~$ "
            + TerminalFX.c('reset') + TerminalFX.c('white')
        )

    @staticmethod
    def log(log_type, message):
        """Display syslog-style hacker logs with color-coded severity."""
        timestamp = time.strftime("%H:%M:%S")
        if log_type == 'ok':
            prefix = f"{TerminalFX.c('green')}[+] {timestamp}{TerminalFX.c('reset')}"
        elif log_type == 'err':
            prefix = f"{TerminalFX.c('red')}[-] {timestamp}{TerminalFX.c('reset')}"
        elif log_type == 'warn':
            prefix = f"{TerminalFX.c('yellow')}[!] {timestamp}{TerminalFX.c('reset')}"
        elif log_type == 'info':
            prefix = f"{TerminalFX.c('cyan')}[*] {timestamp}{TerminalFX.c('reset')}"
        else:
            prefix = f"{TerminalFX.c('gray')}[ ] {timestamp}{TerminalFX.c('reset')}"
        print(f"{prefix} {message}")

    @staticmethod
    def hex_dump_preview(data: bytes, length: int = 16):
        """Print a miniature forensic hex-dump of the first N bytes."""
        preview = data[:length]
        hex_str = ' '.join(f'{b:02x}' for b in preview)
        ascii_str = ''.join(chr(b) if 32 <= b < 127 else '.' for b in preview)
        print(f"{TerminalFX.c('gray')}    00000000  {hex_str:<48}  {ascii_str}{TerminalFX.c('reset')}")


# ==============================================================================
# IMAGE LSB ENGINE (STEGANOGRAPHIC LOGIC)
# ==============================================================================

class LSBSteganography:
    """
    LSB steganography engine for PNG images with a 4-byte big-endian length prefix.
    Stream format: [uint32: payload_length][raw payload bytes]
    """

    @staticmethod
    def _bytes_to_bits(data: bytes) -> list:
        """Convert a byte sequence into a flat list of individual bits (0/1)."""
        # Start with an empty list that will collect every bit, in order.
        bits = []
        # Walk through each byte of the input data one at a time.
        for byte in data:
            # Format the byte as an 8-character '0'/'1' string, zero-padded.
            binary_string = f"{byte:08b}"
            # Turn each character into an int (0 or 1) and append it to the list.
            bits.extend([int(b) for b in binary_string])
        # Hand back the complete flat list of bits.
        return bits

    @staticmethod
    def _bits_to_bytes(bits: list) -> bytes:
        """Reassemble a flat list of bits back into a bytes object."""
        # Collector list for the finished byte values.
        result_bytes = []
        # Running accumulator used to build up one byte, 1 bit at a time.
        current_byte = 0
        # Iterate with an index so we know when we've collected a full byte.
        for i, bit in enumerate(bits):
            # Shift what we have so far left by one, then OR in the new bit.
            current_byte = (current_byte << 1) | bit
            # Every 8th bit completes one byte; flush it and reset the accumulator.
            if (i + 1) % 8 == 0:
                result_bytes.append(current_byte)
                current_byte = 0
        # Convert the list of ints into an immutable bytes object and return it.
        return bytes(result_bytes)

    @staticmethod
    def _check_capacity(img_array: np.ndarray, bits_needed: int) -> bool:
        """Check whether the cover image has enough pixel channels to hide the payload."""
        # Total available bit slots: 3 color channels (R, G, B) per pixel.
        capacity = img_array.size * 3
        # If we need more bits than the image can offer, fail with a clear message.
        if bits_needed > capacity:
            # Work out how many pixels WOULD be needed, for a helpful error message.
            pixels_needed = (bits_needed + 2) // 3
            TerminalFX.log('err', f"Insufficient capacity: needs {pixels_needed} pixels, has {img_array.size}")
            return False
        # Otherwise there is enough room to proceed.
        return True

    @staticmethod
    def hide(cover_png: str, file_to_hide: str, output_file: str) -> bool:
        """Embed any file inside a PNG image using LSB substitution."""
        try:
            # Make sure the cover image actually exists before doing any work.
            if not os.path.exists(cover_png):
                TerminalFX.log('err', f"Cover image not found: {cover_png}")
                return False
            # Make sure the file we're hiding actually exists before doing any work.
            if not os.path.exists(file_to_hide):
                TerminalFX.log('err', f"Secret file not found: {file_to_hide}")
                return False

            # Read the entire secret file into memory as raw bytes.
            with open(file_to_hide, 'rb') as f:
                data = f.read()

            # Record the exact byte length of the secret payload.
            length = len(data)
            # Build the final payload: a 4-byte big-endian length header + the raw data.
            payload = struct.pack('>I', length) + data
            # Flatten the payload bytes into a list of individual bits to embed.
            bits = LSBSteganography._bytes_to_bits(payload)

            # Open the cover image file with Pillow.
            img = Image.open(cover_png)
            # LSB embedding needs a consistent 3-channel layout, so force RGB mode.
            if img.mode != 'RGB':
                TerminalFX.log('warn', f"Converting mode {img.mode} → RGB...")
                img = img.convert('RGB')
            # Convert the Pillow image into a NumPy array for fast pixel-level edits.
            img_array = np.array(img)

            # Abort early if the image is too small to hold the whole payload.
            if not LSBSteganography._check_capacity(img_array, len(bits)):
                return False

            # Announce the start of the embedding pass.
            TerminalFX.log('info', f"Injecting {length} bytes into LSB planes...")
            # Index into the `bits` list tracking how many bits have been written so far.
            idx = 0
            # Unpack the image shape into rows, columns, and color channels.
            rows, cols, channels = img_array.shape
            # Walk every pixel row by row...
            for i in range(rows):
                # ...then every pixel in that row...
                for j in range(cols):
                    # ...then every color channel (R, G, B) of that pixel.
                    for k in range(channels):
                        # Only keep writing while there are still payload bits left.
                        if idx < len(bits):
                            # Clear the channel's least significant bit (& 0xFE), then
                            # OR in the next payload bit to replace it.
                            img_array[i, j, k] = (img_array[i, j, k] & 0xFE) | bits[idx]
                            # Move on to the next payload bit.
                            idx += 1

            # Write the modified pixel array back out as a new PNG file.
            Image.fromarray(img_array).save(output_file)
            # Compute what percentage of the image's total capacity was actually used.
            usage = (idx / (img_array.size * 3)) * 100

            # Report success along with basic stats and a forensic preview.
            TerminalFX.log('ok', f"Stego-image generated: {output_file}")
            TerminalFX.log('info', f"Capacity consumed: {idx}/{img_array.size*3} bits ({usage:.2f}%)")
            TerminalFX.log('info', f"Payload preview:")
            TerminalFX.hex_dump_preview(payload[:32])
            return True

        except Exception as e:
            # Catch-all so a bad path or corrupt file doesn't crash the whole program.
            TerminalFX.log('err', f"LSB injection failed: {e}")
            return False

    @staticmethod
    def extract(stego_file: str, output_file: str) -> bool:
        """Recover a hidden file from a stego PNG by reading the LSB length header first."""
        try:
            # Confirm the stego image actually exists before trying to read it.
            if not os.path.exists(stego_file):
                TerminalFX.log('err', f"Stego image not found: {stego_file}")
                return False

            # Open the stego image with Pillow.
            img = Image.open(stego_file)
            # Normalize to RGB so channel indexing matches the embedding step exactly.
            if img.mode != 'RGB':
                img = img.convert('RGB')
            # Convert to a NumPy array for fast per-pixel bit extraction.
            img_array = np.array(img)

            # Announce that the scan is starting.
            TerminalFX.log('info', f"Scanning LSB planes of {stego_file}...")
            # Collector list for every extracted least-significant bit.
            bits = []
            # Walk every row...
            for i in range(img_array.shape[0]):
                # ...every column...
                for j in range(img_array.shape[1]):
                    # ...and every one of the 3 color channels.
                    for k in range(3):
                        # Isolate the LSB with a bitwise AND against 1 and store it.
                        bits.append(img_array[i, j, k] & 1)

            # Reassemble the raw bit stream back into a bytes object.
            total_bytes = LSBSteganography._bits_to_bytes(bits)

            # We need at least 4 bytes to even read the length header.
            if len(total_bytes) < 4:
                TerminalFX.log('err', "Insufficient data: no length header detected.")
                return False

            # Decode the first 4 bytes as a big-endian unsigned 32-bit payload length.
            length = struct.unpack('>I', total_bytes[:4])[0]
            TerminalFX.log('info', f"Header decoded: payload_size = {length} bytes")

            # Make sure the image actually contained that many payload bytes.
            if len(total_bytes) < 4 + length:
                TerminalFX.log('err', f"Truncated payload. Expected: {length}, available: {len(total_bytes)-4}")
                return False

            # Slice out exactly the payload, skipping the 4-byte length header.
            file_bytes = total_bytes[4:4 + length]

            # Write the recovered bytes out to the requested output path.
            with open(output_file, 'wb') as f:
                f.write(file_bytes)

            # Report success with a size summary and a forensic hex preview.
            TerminalFX.log('ok', f"File extracted: {output_file} ({length} bytes)")
            TerminalFX.log('info', f"Recovered content preview:")
            TerminalFX.hex_dump_preview(file_bytes[:32])
            return True

        except Exception as e:
            # Catch-all so a malformed stego file doesn't crash the whole program.
            TerminalFX.log('err', f"LSB extraction failed: {e}")
            return False


# ==============================================================================
# AUDIO LSB ENGINE (IMPROVED STEGANOGRAPHIC LOGIC)
# ==============================================================================

class AudioSteganography:
    """
    LSB steganography engine for uncompressed WAV audio.
    Uses a 4-byte big-endian length prefix (same robust format as the image engine).
    Supports both mono and stereo, 8-bit unsigned and 16-bit signed PCM.
    """

    @staticmethod
    def _bytes_to_bits(data: bytes) -> list:
        """Convert a byte sequence into a flat list of individual bits (0/1)."""
        # Initialize an empty list that will store every bit in order.
        bits = []
        # Loop over each byte in the input bytes object.
        for byte in data:
            # Format the byte as an 8-character binary string with leading zeros.
            binary_string = f"{byte:08b}"
            # Convert each character to an integer and append to the master list.
            bits.extend([int(b) for b in binary_string])
        # Return the complete flat list of bits.
        return bits

    @staticmethod
    def _bits_to_bytes(bits: list) -> bytes:
        """Reassemble a flat list of bits back into a bytes object."""
        # Create an empty list to collect reconstructed bytes.
        result_bytes = []
        # Initialize an accumulator variable to build one byte at a time.
        current_byte = 0
        # Walk through the bit list with index and value.
        for i, bit in enumerate(bits):
            # Shift the accumulated byte left by one position to make room.
            current_byte = (current_byte << 1) | bit
            # Whenever we have accumulated exactly 8 bits, finalize the byte.
            if (i + 1) % 8 == 0:
                # Append the completed byte to the result list.
                result_bytes.append(current_byte)
                # Reset the accumulator to zero for the next byte.
                current_byte = 0
        # Convert the list of integers into an immutable bytes object.
        return bytes(result_bytes)

    @staticmethod
    def _check_capacity(total_samples: int, bits_needed: int) -> bool:
        """Verify that the WAV file has enough audio samples to hide the payload."""
        # If the number of bits to hide exceeds the number of available samples, fail.
        if bits_needed > total_samples:
            # Log the capacity error with concrete numbers.
            TerminalFX.log('err', f"Insufficient capacity: needs {bits_needed} samples, has {total_samples}")
            # Return False to signal that embedding cannot proceed.
            return False
        # If capacity is sufficient, return True to allow the operation.
        return True

    @staticmethod
    def hide_file_in_wav(secret_path: str, wav_path: str, output_wav: str) -> bool:
        """
        Hide any file inside an uncompressed WAV audio file using LSB substitution.
        Each audio sample donates its least significant bit to one payload bit.
        """
        try:
            # Verify that the secret file exists on disk before proceeding.
            if not os.path.exists(secret_path):
                # Log an error and abort if the payload file is missing.
                TerminalFX.log('err', f"Secret file not found: {secret_path}")
                return False
            # Verify that the carrier WAV file exists on disk before proceeding.
            if not os.path.exists(wav_path):
                # Log an error and abort if the carrier audio is missing.
                TerminalFX.log('err', f"Carrier WAV not found: {wav_path}")
                return False

            # Open the secret file in binary read mode and load its entire contents.
            with open(secret_path, 'rb') as f:
                secret_data = f.read()

            # Measure the exact byte length of the secret file.
            payload_length = len(secret_data)
            # Build the payload: first 4 bytes encode the length as big-endian uint32,
            # followed immediately by the raw secret bytes.
            payload = struct.pack('>I', payload_length) + secret_data
            # Convert the complete payload (header + data) into a flat bit list.
            bits = AudioSteganography._bytes_to_bits(payload)

            # Open the carrier WAV file using the standard wave module.
            with wave.open(wav_path, 'rb') as wav:
                # Read all the audio parameter metadata (channels, width, rate, etc.).
                params = wav.getparams()
                # Read all audio sample frames into a single bytes buffer.
                frames = wav.readframes(wav.getnframes())

                # Determine the number of audio channels (1=mono, 2=stereo).
                n_channels = params.nchannels
                # Determine the byte width of each sample (1=8-bit, 2=16-bit).
                sample_width = params.sampwidth

                # Choose the correct struct format to unpack the raw frames into integers.
                if sample_width == 1:
                    # 8-bit PCM is unsigned; use 'B' format (unsigned char).
                    fmt = f"{len(frames)}B"
                elif sample_width == 2:
                    # 16-bit PCM is signed; use 'h' format (signed short).
                    fmt = f"{len(frames)//2}h"
                else:
                    # If the sample width is neither 1 nor 2, abort with an error.
                    TerminalFX.log('err', f"Unsupported sample width: {sample_width} bytes")
                    return False

                # Unpack the raw byte frames into a mutable Python list of integers.
                samples = list(struct.unpack(fmt, frames))

            # Each sample provides exactly 1 LSB bit, regardless of channels or width.
            total_samples = len(samples)
            # Validate that the audio file is large enough to hold the payload bits.
            if not AudioSteganography._check_capacity(total_samples, len(bits)):
                return False

            # Inform the user that the embedding process is starting.
            TerminalFX.log('info', f"Injecting {payload_length} bytes into audio LSBs...")
            # Initialize a counter to track how many bits have been embedded so far.
            idx = 0
            # Traverse the sample list sequentially.
            for i in range(total_samples):
                # Only modify samples while there are still payload bits remaining.
                if idx < len(bits):
                    # If the current payload bit is 1, force the sample's LSB to 1.
                    if bits[idx] == 1:
                        samples[i] = samples[i] | 1
                    # If the current payload bit is 0, force the sample's LSB to 0.
                    else:
                        samples[i] = samples[i] & ~1
                    # Advance the bit counter so the next bit goes into the next sample.
                    idx += 1

            # Repack the modified integer samples back into raw bytes using the same format.
            modified_frames = struct.pack(fmt, *samples)

            # Create the output WAV file and write the modified audio back to disk.
            with wave.open(output_wav, 'wb') as output:
                # Copy the original audio parameters (rate, channels, width) unchanged.
                output.setparams(params)
                # Write the modified raw frames into the new WAV file.
                output.writeframes(modified_frames)

            # Calculate the percentage of total sample capacity that was consumed.
            usage = (idx / total_samples) * 100
            # Report success with file path and capacity statistics.
            TerminalFX.log('ok', f"Stego-audio generated: {output_wav}")
            TerminalFX.log('info', f"Capacity consumed: {idx}/{total_samples} samples ({usage:.2f}%)")
            TerminalFX.log('info', f"Payload preview:")
            TerminalFX.hex_dump_preview(payload[:32])
            return True

        except Exception as e:
            # Catch any unexpected exception, log it, and return failure.
            TerminalFX.log('err', f"Audio LSB injection failed: {e}")
            return False

    @staticmethod
    def extract_file_from_wav(stego_wav: str, output_file: str) -> bool:
        """
        Recover a hidden file from a stego WAV by reading the LSB length header first.
        """
        try:
            # Verify that the stego WAV file exists before attempting extraction.
            if not os.path.exists(stego_wav):
                TerminalFX.log('err', f"Stego WAV not found: {stego_wav}")
                return False

            # Open the stego WAV file using the standard wave module.
            with wave.open(stego_wav, 'rb') as wav:
                # Read all the audio parameter metadata.
                params = wav.getparams()
                # Read all audio sample frames into a single bytes buffer.
                frames = wav.readframes(wav.getnframes())
                # Determine the byte width of each sample.
                sample_width = params.sampwidth

                # Choose the correct struct format to unpack the raw frames.
                if sample_width == 1:
                    fmt = f"{len(frames)}B"
                elif sample_width == 2:
                    fmt = f"{len(frames)//2}h"
                else:
                    TerminalFX.log('err', f"Unsupported sample width: {sample_width} bytes")
                    return False

                # Unpack the raw byte frames into a Python list of integers.
                samples = list(struct.unpack(fmt, frames))

            # Inform the user that the extraction scan has begun.
            TerminalFX.log('info', f"Scanning audio LSBs of {stego_wav}...")
            # Prepare an empty list to collect every LSB bit from the audio samples.
            bits = []
            # Iterate over every sample in the list.
            for sample in samples:
                # Isolate the least significant bit using bitwise AND with 1.
                # Append that single bit (0 or 1) to the collection list.
                bits.append(sample & 1)

            # Convert the massive bit list back into a contiguous bytes object.
            all_bytes = AudioSteganography._bits_to_bytes(bits)

            # Sanity check: the stream must contain at least 4 bytes for the length header.
            if len(all_bytes) < 4:
                TerminalFX.log('err', "Insufficient data: no length header detected.")
                return False

            # Decode the first 4 bytes as a big-endian unsigned 32-bit integer.
            # This value tells us exactly how many payload bytes follow the header.
            payload_length = struct.unpack('>I', all_bytes[:4])[0]
            TerminalFX.log('info', f"Header decoded: payload_size = {payload_length} bytes")

            # Ensure the total extracted bytes cover both the 4-byte header and the payload.
            if len(all_bytes) < 4 + payload_length:
                TerminalFX.log('err', f"Truncated payload. Expected: {payload_length}, available: {len(all_bytes)-4}")
                return False

            # Slice out exactly the payload bytes, skipping the 4-byte length prefix.
            file_bytes = all_bytes[4:4 + payload_length]

            # Write the recovered bytes to the user-specified output file path.
            with open(output_file, 'wb') as f:
                f.write(file_bytes)

            # Report successful extraction with size and a forensic preview.
            TerminalFX.log('ok', f"File extracted: {output_file} ({payload_length} bytes)")
            TerminalFX.log('info', f"Recovered content preview:")
            TerminalFX.hex_dump_preview(file_bytes[:32])
            return True

        except Exception as e:
            # Catch and report any extraction failure.
            TerminalFX.log('err', f"Audio LSB extraction failed: {e}")
            return False


# ==============================================================================
# VIDEO LSB ENGINE (FRAME-BASED, LOSSLESS CONTAINER REQUIRED)
# ==============================================================================

class VideoSteganography:
    """
    LSB steganography engine for video files.

    IMPORTANT LIMITATION: ordinary compressed formats (H.264/H.265/VP9 inside
    .mp4, .mov, .webm, etc.) are "lossy" — they intentionally discard the exact
    pixel values we would be hiding data in, which destroys the payload. To
    keep the hidden bits intact, this engine always re-encodes the OUTPUT
    video using a lossless codec (FFV1 in an .mkv container, with a raw/
    uncompressed AVI fallback if FFV1 isn't available on this machine).

    OpenCV's VideoWriter cannot carry an audio track through on its own, so
    the pixel-embedding pass first produces a SILENT lossless video. If the
    original carrier has its own audio track, this engine then calls the
    bundled ffmpeg binary (via imageio-ffmpeg) to remux that original audio
    stream back alongside the new lossless video stream — using a plain
    stream copy (`-c copy`), never a re-encode, so the hidden LSB bits in the
    video frames are never touched. If ffmpeg is unavailable for some reason,
    or the carrier had no audio track to begin with, the final output simply
    stays silent and a warning is logged.

    Stream format is identical to the image/audio engines:
    [uint32 big-endian: payload_length][raw payload bytes], split one bit at
    a time across the least significant bit of every B, G, R channel of every
    pixel, frame by frame, in raster order.
    """

    # Ordered list of (fourcc, file_extension) pairs to try, most-preferred first.
    _LOSSLESS_CODECS = [
        ("FFV1", ".mkv"),  # FFmpeg lossless intra codec — small + exact.
        ("HFYU", ".avi"),  # HuffYUV — lossless, widely supported fallback.
        ("I420", ".avi"),  # Raw planar YUV — always lossless, large files.
    ]

    @staticmethod
    def _bytes_to_bits(data: bytes) -> list:
        """Convert a byte sequence into a flat list of individual bits (0/1)."""
        # Collector for every bit extracted from the input bytes.
        bits = []
        # Visit each byte of the payload in order.
        for byte in data:
            # Render the byte as an 8-digit zero-padded binary string.
            binary_string = f"{byte:08b}"
            # Expand each '0'/'1' character into an int and store it.
            bits.extend([int(b) for b in binary_string])
        # Return the fully flattened bit list.
        return bits

    @staticmethod
    def _bits_to_bytes(bits: list) -> bytes:
        """Reassemble a flat list of bits back into a bytes object."""
        # Collector list for completed byte values.
        result_bytes = []
        # Accumulator used to build one byte, 1 bit at a time.
        current_byte = 0
        # Walk the bit list with an index so we can detect byte boundaries.
        for i, bit in enumerate(bits):
            # Shift left to make room, then OR in the new bit at position 0.
            current_byte = (current_byte << 1) | bit
            # Every 8 bits make a full byte; flush and reset the accumulator.
            if (i + 1) % 8 == 0:
                result_bytes.append(current_byte)
                current_byte = 0
        # Convert the finished list of ints into an immutable bytes object.
        return bytes(result_bytes)

    @staticmethod
    def _open_lossless_writer(width: int, height: int, fps: float, base_output_path: str):
        """Try each lossless codec in order and return the first VideoWriter
        that successfully opens, along with the actual output path used
        (the extension may change depending on which codec was accepted)."""
        # Strip any extension the caller supplied; we pick our own per codec.
        base_no_ext, _ = os.path.splitext(base_output_path)

        # Try every candidate codec in preference order.
        for fourcc_str, ext in VideoSteganography._LOSSLESS_CODECS:
            # Build the four-character-code OpenCV needs to select the codec.
            fourcc = cv2.VideoWriter_fourcc(*fourcc_str)
            # Build the actual output file path using this codec's extension.
            candidate_path = base_no_ext + ext
            # Ask OpenCV to open a writer with this codec/container combo.
            writer = cv2.VideoWriter(candidate_path, fourcc, fps, (width, height))
            # VideoWriter.isOpened() tells us whether the codec is actually available.
            if writer.isOpened():
                TerminalFX.log('info', f"Using lossless codec '{fourcc_str}' → {candidate_path}")
                return writer, candidate_path
            # Not available: release the failed handle and try the next codec.
            writer.release()

        # None of the lossless codecs were available on this machine.
        return None, None

    @staticmethod
    def _check_capacity(total_pixel_slots: int, bits_needed: int) -> bool:
        """Verify the video has enough pixel-channel slots across all its
        frames to hold the payload bits."""
        # Compare required bits against total available (pixels * 3 channels * frames).
        if bits_needed > total_pixel_slots:
            # Translate the shortfall into an approximate number of frames needed,
            # just to give the user a more intuitive error message.
            TerminalFX.log('err', f"Insufficient capacity: needs {bits_needed} bit-slots, has {total_pixel_slots}")
            return False
        # Enough room is available.
        return True

    @staticmethod
    def _source_has_audio(ffmpeg_path: str, source_video: str) -> bool:
        """Probe whether `source_video` contains at least one audio stream,
        by running ffmpeg with no output and scanning its stderr stream
        report (imageio-ffmpeg only bundles ffmpeg, not a separate ffprobe)."""
        try:
            # "-hide_banner" trims noise; we don't pass an output file, so
            # ffmpeg just prints the input's stream info and exits with an error,
            # which is fine — we only care about the text it printed.
            result = subprocess.run(
                [ffmpeg_path, "-hide_banner", "-i", source_video],
                capture_output=True, text=True, timeout=30,
            )
            # ffmpeg writes stream info ("Stream #0:x: Audio: ...") to stderr.
            return "Audio:" in result.stderr
        except Exception:
            # If the probe itself fails for any reason, assume no audio so we
            # fall back to the safe (silent-output) path instead of crashing.
            return False

    @staticmethod
    def _remux_audio_back(original_carrier: str, silent_video_path: str, final_output_path: str) -> bool:
        """Mux the original carrier's audio track alongside the freshly
        generated silent lossless video, using a pure stream copy so the
        LSB-embedded video frames are never re-encoded or altered."""
        try:
            # Resolve the path to the bundled, portable ffmpeg executable.
            ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception as e:
            # Bundled binary missing/corrupt: nothing we can do, stay silent.
            TerminalFX.log('warn', f"ffmpeg binary unavailable ({e}); output will be silent.")
            return False

        # Skip the remux attempt entirely if the carrier never had audio.
        if not VideoSteganography._source_has_audio(ffmpeg_path, original_carrier):
            TerminalFX.log('warn', "Carrier video has no audio track; output will be silent.")
            return False

        # Build the ffmpeg command:
        #   -i silent_video_path   -> input 0: our new lossless (silent) video
        #   -i original_carrier    -> input 1: the original carrier (for its audio)
        #   -map 0:v:0             -> take the video stream from input 0 only
        #   -map 1:a:0?            -> take the first audio stream from input 1,
        #                             the trailing "?" makes this mapping optional
        #                             so ffmpeg won't error out if it's missing
        #   -c copy                -> stream copy BOTH outputs: no re-encoding,
        #                             so the embedded LSB video bits stay intact
        #   -shortest              -> trim to the shorter of video/audio, in case
        #                             frame counts and audio duration don't match
        cmd = [
            ffmpeg_path, "-y",
            "-i", silent_video_path,
            "-i", original_carrier,
            "-map", "0:v:0",
            "-map", "1:a:0?",
            "-c", "copy",
            "-shortest",
            final_output_path,
        ]
        try:
            # Run the remux. A non-zero exit code means ffmpeg rejected something
            # (e.g. incompatible audio codec for the chosen container).
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if result.returncode != 0:
                TerminalFX.log('warn', "Audio remux failed; keeping silent video output.")
                if result.stderr:
                    TerminalFX.log('warn', result.stderr.strip().splitlines()[-1])
                return False
            TerminalFX.log('ok', "Original audio track remuxed back into the stego video.")
            return True
        except Exception as e:
            TerminalFX.log('warn', f"Audio remux failed ({e}); keeping silent video output.")
            return False

    @staticmethod
    def hide_file_in_video(secret_path: str, video_path: str, output_video: str) -> bool:
        """Embed any file inside a video's pixel LSBs, frame by frame, and
        re-encode the result with a lossless codec so the hidden bits survive."""
        try:
            # Confirm the secret payload file exists before doing any work.
            if not os.path.exists(secret_path):
                TerminalFX.log('err', f"Secret file not found: {secret_path}")
                return False
            # Confirm the carrier video file exists before doing any work.
            if not os.path.exists(video_path):
                TerminalFX.log('err', f"Carrier video not found: {video_path}")
                return False

            # Read the entire secret file into memory as raw bytes.
            with open(secret_path, 'rb') as f:
                secret_data = f.read()

            # Record the exact byte length of the secret payload.
            payload_length = len(secret_data)
            # Build the payload: 4-byte big-endian length header + raw secret bytes.
            payload = struct.pack('>I', payload_length) + secret_data
            # Flatten the payload into a list of bits to embed one at a time.
            bits = VideoSteganography._bytes_to_bits(payload)

            # Open the carrier video for frame-by-frame reading.
            capture = cv2.VideoCapture(video_path)
            # Abort if OpenCV couldn't open the container/codec at all.
            if not capture.isOpened():
                TerminalFX.log('err', f"Could not open carrier video: {video_path}")
                return False

            # Pull basic stream metadata needed to size the output writer identically.
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
            frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

            # Each pixel contributes 3 channels (B, G, R) of 1 LSB bit each.
            total_pixel_slots = width * height * 3 * max(frame_count, 1)
            # Verify the carrier has enough room for the whole payload.
            if not VideoSteganography._check_capacity(total_pixel_slots, len(bits)):
                capture.release()
                return False

            # First, write the LSB-embedded frames to a SILENT temporary file —
            # we give it its own "_video_only" name so it never collides with
            # the final (possibly audio-remuxed) output path chosen below.
            base_no_ext, _ = os.path.splitext(output_video)
            silent_target = base_no_ext + "_video_only"

            # Open a lossless VideoWriter; without this, re-encoding would corrupt the payload.
            writer, silent_path = VideoSteganography._open_lossless_writer(width, height, fps, silent_target)
            if writer is None:
                TerminalFX.log('err', "No lossless codec (FFV1/HuffYUV/raw) available on this system.")
                capture.release()
                return False

            # Announce the start of the frame-by-frame embedding pass.
            TerminalFX.log('info', f"Injecting {payload_length} bytes across video frames...")
            # Running index into `bits`, tracking how many bits have been written so far.
            idx = 0
            # Counter of frames processed, just for the progress log below.
            frame_number = 0

            # Keep reading frames until the source video is exhausted.
            while True:
                # Pull the next frame; `ok` is False once the stream ends.
                ok, frame = capture.read()
                if not ok:
                    break

                # Only touch pixels while there are still payload bits left to embed.
                if idx < len(bits):
                    # Flatten the frame's (H, W, 3) array into a 1-D view for fast iteration.
                    flat = frame.reshape(-1)
                    # Walk every channel value in raster order within this frame.
                    for pos in range(flat.shape[0]):
                        if idx >= len(bits):
                            break
                        # Clear the LSB and OR in the next payload bit, same trick as the image engine.
                        flat[pos] = (flat[pos] & 0xFE) | bits[idx]
                        idx += 1
                    # reshape() returned a view in this case, but we reassign defensively
                    # in case NumPy had to copy, so the modified data is kept.
                    frame = flat.reshape(frame.shape)

                # Write the (possibly modified) frame out to the lossless container.
                writer.write(frame)
                frame_number += 1

            # Release both the reader and writer handles now that we're done.
            capture.release()
            writer.release()

            # If we ran out of frames before embedding the full payload, that's a bug
            # in the capacity check above, but we guard against it anyway.
            if idx < len(bits):
                TerminalFX.log('err', "Ran out of frames before the full payload was embedded.")
                return False

            # Compute how much of the total available capacity was actually used.
            usage = (idx / total_pixel_slots) * 100

            # The silent file's extension (chosen by whichever lossless codec
            # opened successfully) decides the final container's extension too,
            # since remuxing never changes the video codec/container type.
            _, silent_ext = os.path.splitext(silent_path)
            final_output_path = base_no_ext + silent_ext

            # Attempt to remux the ORIGINAL carrier's audio track back in,
            # via a pure stream copy that never touches the hidden video bits.
            TerminalFX.log('info', "Attempting to restore original audio track...")
            audio_restored = VideoSteganography._remux_audio_back(video_path, silent_path, final_output_path)

            if audio_restored:
                # Remux succeeded: the silent intermediate is no longer needed.
                os.remove(silent_path)
                actual_output_path = final_output_path
            else:
                # No audio to restore, or ffmpeg unavailable/failed: keep the
                # silent video as-is, renaming it to the path the user expects.
                if os.path.abspath(silent_path) != os.path.abspath(final_output_path):
                    os.replace(silent_path, final_output_path)
                actual_output_path = final_output_path

            # Report success, including the real output path (extension may have changed).
            TerminalFX.log('ok', f"Stego-video generated: {actual_output_path}")
            TerminalFX.log('info', f"Frames processed: {frame_number}")
            TerminalFX.log('info', f"Capacity consumed: {idx}/{total_pixel_slots} bits ({usage:.2f}%)")
            if not audio_restored:
                TerminalFX.log('warn', "Final output has no audio track.")
            TerminalFX.log('info', f"Payload preview:")
            TerminalFX.hex_dump_preview(payload[:32])
            return True

        except Exception as e:
            # Catch-all so a bad codec/path/frame doesn't crash the whole program.
            TerminalFX.log('err', f"Video LSB injection failed: {e}")
            return False

    @staticmethod
    def extract_file_from_video(stego_video: str, output_file: str) -> bool:
        """Recover a hidden file from a stego video by reading the LSB length
        header first, then pulling exactly as many bits as it specifies."""
        try:
            # Confirm the stego video file exists before trying to read it.
            if not os.path.exists(stego_video):
                TerminalFX.log('err', f"Stego video not found: {stego_video}")
                return False

            # Open the stego video for frame-by-frame reading.
            capture = cv2.VideoCapture(stego_video)
            # Abort if OpenCV couldn't open the container/codec at all.
            if not capture.isOpened():
                TerminalFX.log('err', f"Could not open stego video: {stego_video}")
                return False

            # Announce that the scan has begun.
            TerminalFX.log('info', f"Scanning video LSB planes of {stego_video}...")

            # Collector for every extracted bit, across however many frames we need.
            bits = []
            # We don't yet know the payload length, so start by reading just enough
            # bits for the 4-byte (32-bit) header, then extend once we know more.
            header_bits_needed = 32
            payload_length = None

            # Keep reading frames until we've recovered the full declared payload.
            while True:
                ok, frame = capture.read()
                if not ok:
                    break

                # Flatten this frame's channel values into a 1-D view for iteration.
                flat = frame.reshape(-1)
                # Pull the LSB out of every channel value in raster order.
                for value in flat:
                    bits.append(int(value) & 1)

                # Once we have enough bits for the header, decode it a single time.
                if payload_length is None and len(bits) >= header_bits_needed:
                    header_bytes = VideoSteganography._bits_to_bytes(bits[:header_bits_needed])
                    payload_length = struct.unpack('>I', header_bytes)[0]
                    TerminalFX.log('info', f"Header decoded: payload_size = {payload_length} bytes")

                # Stop reading more frames as soon as we have the full payload's worth of bits.
                if payload_length is not None and len(bits) >= header_bits_needed + payload_length * 8:
                    break

            # Done reading; release the video handle.
            capture.release()

            # If we never even got the header, the video is too short / not a stego file.
            if payload_length is None:
                TerminalFX.log('err', "Insufficient data: no length header detected.")
                return False

            # Make sure we actually gathered enough bits to cover the whole payload.
            total_bits_needed = header_bits_needed + payload_length * 8
            if len(bits) < total_bits_needed:
                recovered_bytes = (len(bits) - header_bits_needed) // 8
                TerminalFX.log('err', f"Truncated payload. Expected: {payload_length}, available: {recovered_bytes}")
                return False

            # Convert just the payload portion of the bit stream back into bytes.
            payload_bits = bits[header_bits_needed:total_bits_needed]
            file_bytes = VideoSteganography._bits_to_bytes(payload_bits)

            # Write the recovered bytes out to the requested output path.
            with open(output_file, 'wb') as f:
                f.write(file_bytes)

            # Report success with a size summary and a forensic hex preview.
            TerminalFX.log('ok', f"File extracted: {output_file} ({payload_length} bytes)")
            TerminalFX.log('info', f"Recovered content preview:")
            TerminalFX.hex_dump_preview(file_bytes[:32])
            return True

        except Exception as e:
            # Catch-all so a malformed/foreign video doesn't crash the whole program.
            TerminalFX.log('err', f"Video LSB extraction failed: {e}")
            return False


# ==============================================================================
# CAPACITY PRE-FLIGHT SCANNER
# ==============================================================================

class CapacityScanner:
    """
    Pre-flight capacity calculator.

    Every hide() routine already refuses to embed a payload that doesn't fit,
    but it only finds out AFTER reading the whole secret file and starting
    the (sometimes slow, especially for video) embedding loop. This class
    answers the capacity question up front — "how big can my secret file be
    for this specific carrier?" — so the user can abort in one second instead
    of waiting through a long run that was always going to fail.
    """

    # Every engine's payload format is [4-byte big-endian length][raw bytes],
    # so 4 bytes of every carrier's capacity are permanently reserved for the
    # header and never available to the secret file itself.
    HEADER_BYTES = 4

    # Width of the ASCII usage bar printed in the report, in characters.
    _BAR_WIDTH = 40

    @staticmethod
    def scan_image_channels(cover_path: str):
        """Return how many LSB-capable color channels a PNG/Pillow-readable
        image offers (width * height * 3 channels), or None on failure."""
        try:
            # Make sure the cover file actually exists before opening it.
            if not os.path.exists(cover_path):
                TerminalFX.log('err', f"Cover image not found: {cover_path}")
                return None
            # Open the image so Pillow can report its pixel dimensions.
            img = Image.open(cover_path)
            # Force RGB so the channel count always matches the embedding step.
            if img.mode != 'RGB':
                img = img.convert('RGB')
            # Pillow images expose their pixel dimensions as a (width, height) tuple.
            width, height = img.size
            # Each pixel offers 3 one-bit LSB slots: one per color channel.
            return width * height * 3
        except Exception as e:
            # Any read/parsing failure is reported and treated as "no capacity".
            TerminalFX.log('err', f"Could not inspect cover image: {e}")
            return None

    @staticmethod
    def scan_audio_channels(wav_path: str):
        """Return how many LSB-capable samples a WAV file offers
        (frame count * channel count), or None on failure."""
        try:
            # Make sure the carrier file actually exists before opening it.
            if not os.path.exists(wav_path):
                TerminalFX.log('err', f"Carrier WAV not found: {wav_path}")
                return None
            # Open the WAV file just to read its header parameters.
            with wave.open(wav_path, 'rb') as wav:
                # getparams() exposes nframes and nchannels without reading all audio data.
                params = wav.getparams()
                # Every individual sample (per channel, per frame) donates exactly 1 LSB bit.
                return params.nframes * params.nchannels
        except Exception as e:
            # Any read/parsing failure is reported and treated as "no capacity".
            TerminalFX.log('err', f"Could not inspect carrier WAV: {e}")
            return None

    @staticmethod
    def scan_video_channels(video_path: str):
        """Return how many LSB-capable channel-slots a video offers
        (width * height * 3 channels * frame count), or None on failure."""
        try:
            # Make sure the carrier file actually exists before opening it.
            if not os.path.exists(video_path):
                TerminalFX.log('err', f"Carrier video not found: {video_path}")
                return None
            # Open the video purely to read its stream metadata (no frame decoding yet).
            capture = cv2.VideoCapture(video_path)
            # Abort if OpenCV couldn't even open the container/codec.
            if not capture.isOpened():
                TerminalFX.log('err', f"Could not open carrier video: {video_path}")
                return None
            # Pull the frame dimensions and total frame count from the container metadata.
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            # Release the handle now that the metadata has been read.
            capture.release()
            # Each pixel in each frame offers 3 one-bit LSB slots (B, G, R channels).
            return width * height * 3 * max(frame_count, 1)
        except Exception as e:
            # Any read/parsing failure is reported and treated as "no capacity".
            TerminalFX.log('err', f"Could not inspect carrier video: {e}")
            return None

    @staticmethod
    def report_and_confirm(label: str, channel_slots, secret_path: str) -> bool:
        """Print a hacker-styled capacity report comparing the secret file's
        size against the carrier's available channel slots, then ask the
        user whether to proceed. Returns True to continue, False to abort."""
        # A None value means the carrier itself could not even be inspected.
        if channel_slots is None:
            return False
        # The secret file must exist so we can measure its exact byte size.
        if not os.path.exists(secret_path):
            TerminalFX.log('err', f"Secret file not found: {secret_path}")
            return False

        # os.path.getsize() gives the exact size of the file to be hidden, in bytes.
        secret_bytes = os.path.getsize(secret_path)
        # Convert the raw bit-slot count into whole bytes of capacity.
        capacity_bytes = channel_slots // 8
        # Subtract the fixed 4-byte length header to get the USABLE capacity.
        usable_bytes = capacity_bytes - CapacityScanner.HEADER_BYTES
        # The payload fits only if it's non-negative in size and within the usable capacity.
        fits = 0 <= secret_bytes <= usable_bytes
        # Compute what percentage of the usable capacity the secret would consume.
        usage_pct = (secret_bytes / usable_bytes * 100) if usable_bytes > 0 else 999.0

        # Render the report header, hacker-style.
        TerminalFX.separator('─', 60, 'dark_green')
        TerminalFX.typing(f"[CAPACITY SCAN] :: {label}", 0.005, 'cyan')
        # Print each measured quantity, right-aligned for easy scanning.
        print(f"    {TerminalFX.c('gray')}carrier capacity   : {capacity_bytes:>14,} bytes{TerminalFX.c('reset')}")
        print(f"    {TerminalFX.c('gray')}header overhead    : {CapacityScanner.HEADER_BYTES:>14,} bytes{TerminalFX.c('reset')}")
        print(f"    {TerminalFX.c('gray')}usable capacity    : {usable_bytes:>14,} bytes{TerminalFX.c('reset')}")
        print(f"    {TerminalFX.c('gray')}secret file size   : {secret_bytes:>14,} bytes{TerminalFX.c('reset')}")

        # Build a simple ASCII usage bar: filled blocks show the % of capacity used.
        filled = min(CapacityScanner._BAR_WIDTH, int(CapacityScanner._BAR_WIDTH * min(usage_pct, 100) / 100))
        # Color the bar green/yellow/red depending on how much capacity is consumed.
        bar_color = 'green' if usage_pct <= 20 else ('yellow' if usage_pct <= 60 else 'red')
        # Compose the bar string: filled blocks followed by empty ones.
        bar = '█' * filled + '░' * (CapacityScanner._BAR_WIDTH - filled)
        print(f"    {TerminalFX.c(bar_color)}[{bar}] {min(usage_pct, 999.9):5.1f}%{TerminalFX.c('reset')}")

        # If the payload simply doesn't fit, report the shortfall and abort immediately.
        if not fits:
            TerminalFX.log('err', f"INSUFFICIENT CAPACITY — secret exceeds carrier by {secret_bytes - usable_bytes:,} bytes.")
            TerminalFX.separator('─', 60, 'dark_green')
            return False

        # Non-fatal warnings: the payload fits, but stealth/performance may suffer.
        if usage_pct > 60:
            TerminalFX.log('warn', "High capacity usage — statistical detectability risk increases.")
        elif usage_pct > 20:
            TerminalFX.log('warn', "Consider a larger carrier or smaller payload for stealth/performance.")

        TerminalFX.separator('─', 60, 'dark_green')
        # Ask the user to confirm before the (possibly slow) embedding pass begins.
        answer = input(TerminalFX.prompt() + "proceed_with_injection? [Y/n] > ").strip().lower()
        # Treat Enter (empty string), 'y', and 'yes' as confirmation; anything else aborts.
        return answer in ('', 'y', 'yes')


# ==============================================================================
# INTERACTIVE MENUS
# ==============================================================================

def animate_scan(duration=1.2):
    """Display a spinning progress bar simulating a forensic scan."""
    # The four characters cycled through to fake a spinning cursor.
    chars = ['|', '/', '-', '\\']
    # Record the start time so we know when `duration` seconds have elapsed.
    start = time.time()
    # Frame counter used to pick which spinner character to show.
    i = 0
    # Keep animating until the requested duration has passed.
    while time.time() - start < duration:
        # Overwrite the current line with the next spinner frame.
        sys.stdout.write('\r' + TerminalFX.c('cyan') + f"    [{chars[i % 4]}] Initializing stego-analysis modules..." + TerminalFX.c('reset'))
        sys.stdout.flush()
        # Pause briefly so the animation is visible rather than instantaneous.
        time.sleep(0.1)
        i += 1
    # Clear the spinner line once the animation is finished.
    sys.stdout.write('\r' + ' ' * 70 + '\r')
    sys.stdout.flush()


def intro_hacker():
    """Immersive boot sequence simulating a compromised terminal."""
    # Wipe the screen so the intro has a clean canvas.
    TerminalFX.clear()
    time.sleep(0.3)
    # Each typing() call simulates the terminal "typing" one boot message.
    TerminalFX.typing("[BOOT] Stego-module kernel loaded...", 0.02, 'gray')
    time.sleep(0.2)
    TerminalFX.typing("[INIT] Verifying bit-plane integrity...", 0.02, 'gray')
    # Show the fake spinning-scan animation for a bit of extra flavor.
    animate_scan(0.8)
    TerminalFX.typing("[OK]   Available LSB planes: RGB-24bit + PCM-16/8bit + YUV-video", 0.02, 'green')
    time.sleep(0.2)
    TerminalFX.typing("[WARN] Educational mode active. No distribution obfuscation.", 0.02, 'yellow')
    time.sleep(0.4)
    TerminalFX.typing("[NET]  Network interface: disconnected (air-gapped mode)", 0.02, 'gray')
    time.sleep(0.5)
    print()
    # The glitch effect reveals the final "access granted" banner.
    TerminalFX.glitch(">> ACCESS GRANTED: BitWhisper v3.0", 4, 'green')
    time.sleep(0.3)
    input(TerminalFX.c('gray') + "\n    [PRESS ENTER TO CONTINUE]" + TerminalFX.c('reset'))


def ask_for_path(message: str) -> str:
    """Prompt the user for a file path and sanitize surrounding quotes."""
    # Read raw input, strip whitespace, then strip any wrapping quote characters
    # the user may have pasted in (common when dragging a file into a terminal).
    path = input(TerminalFX.prompt() + message).strip().strip('"').strip("'")
    # Expand a leading '~' into the user's home directory, if present.
    return os.path.expanduser(path)


def submenu_image_in_image():
    """Handle the 'image-inside-image' covert channel workflow."""
    while True:
        TerminalFX.banner()
        TerminalFX.typing("MODULE: IMAGE INSIDE IMAGE", 0.01, 'cyan')
        TerminalFX.separator()
        print(f"    {TerminalFX.c('green')}1){TerminalFX.c('reset')}  ::  Hide image inside a PNG cover")
        print(f"    {TerminalFX.c('green')}2){TerminalFX.c('reset')}  ::  Extract image from a stego-PNG")
        print(f"    {TerminalFX.c('red')}3){TerminalFX.c('reset')}  ::  Return to main menu")
        TerminalFX.separator()

        option = input(TerminalFX.prompt() + "select_module> ").strip()

        if option == '1':
            TerminalFX.log('info', "Starting LSB injection sequence...")
            # Ask for the cover image and the secret image to be hidden inside it.
            cover = ask_for_path("cover_image_path[PNG] > ")
            secret = ask_for_path("secret_image_path > ")
            # Measure how many LSB channel-slots the cover image actually offers.
            channels = CapacityScanner.scan_image_channels(cover)
            # Show the capacity-vs-secret-size report and ask for confirmation
            # BEFORE asking for the output path or starting the embedding pass.
            if CapacityScanner.report_and_confirm("IMAGE CARRIER", channels, secret):
                output = ask_for_path("output_stego_path[PNG] > ")
                LSBSteganography.hide(cover, secret, output)
            else:
                TerminalFX.log('warn', "Injection aborted by capacity check.")
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '2':
            TerminalFX.log('info', "Starting forensic extraction sequence...")
            stego = ask_for_path("stego_path[PNG] > ")
            output = ask_for_path("recovered_image_path[with real extension] > ")
            LSBSteganography.extract(stego, output)
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '3':
            TerminalFX.typing("[EXIT] Closing image-in-image module...", 0.02, 'gray')
            break
        else:
            TerminalFX.log('err', "Command not recognized.")
            time.sleep(0.8)


def submenu_file_in_image():
    """Handle the 'file-inside-image' data exfiltration workflow."""
    while True:
        TerminalFX.banner()
        TerminalFX.typing("MODULE: FILE INSIDE IMAGE", 0.01, 'cyan')
        TerminalFX.separator()
        print(f"    {TerminalFX.c('green')}1){TerminalFX.c('reset')}  ::  Hide arbitrary file inside a PNG")
        print(f"    {TerminalFX.c('green')}2){TerminalFX.c('reset')}  ::  Extract file from a stego-PNG")
        print(f"    {TerminalFX.c('red')}3){TerminalFX.c('reset')}  ::  Return to main menu")
        TerminalFX.separator()

        option = input(TerminalFX.prompt() + "select_module> ").strip()

        if option == '1':
            TerminalFX.log('info', "Starting payload injection sequence...")
            # Ask for the cover image and the arbitrary payload file to hide inside it.
            cover = ask_for_path("cover_image_path[PNG] > ")
            secret = ask_for_path("payload_file_path > ")
            # Measure how many LSB channel-slots the cover image actually offers.
            channels = CapacityScanner.scan_image_channels(cover)
            # Show the capacity-vs-payload-size report before committing to the run.
            if CapacityScanner.report_and_confirm("IMAGE CARRIER", channels, secret):
                output = ask_for_path("output_stego_path[PNG] > ")
                LSBSteganography.hide(cover, secret, output)
            else:
                TerminalFX.log('warn', "Injection aborted by capacity check.")
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '2':
            TerminalFX.log('info', "Starting forensic recovery sequence...")
            stego = ask_for_path("stego_path[PNG] > ")
            output = ask_for_path("recovered_file_path[with real extension] > ")
            LSBSteganography.extract(stego, output)
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '3':
            TerminalFX.typing("[EXIT] Closing file-in-image module...", 0.02, 'gray')
            break
        else:
            TerminalFX.log('err', "Command not recognized.")
            time.sleep(0.8)


def submenu_audio():
    """Handle the 'file-inside-WAV' covert acoustic channel workflow."""
    while True:
        TerminalFX.banner()
        TerminalFX.typing("MODULE: FILE INSIDE AUDIO (WAV)", 0.01, 'cyan')
        TerminalFX.separator()
        print(f"    {TerminalFX.c('green')}1){TerminalFX.c('reset')}  ::  Hide file inside a WAV carrier")
        print(f"    {TerminalFX.c('green')}2){TerminalFX.c('reset')}  ::  Extract file from a stego-WAV")
        print(f"    {TerminalFX.c('red')}3){TerminalFX.c('reset')}  ::  Return to main menu")
        TerminalFX.separator()

        option = input(TerminalFX.prompt() + "select_module> ").strip()

        if option == '1':
            TerminalFX.log('info', "Starting audio LSB injection sequence...")
            # Ask for the carrier WAV file and the payload file to hide inside it.
            carrier = ask_for_path("carrier_wav_path > ")
            payload = ask_for_path("payload_file_path > ")
            # Measure how many LSB-capable audio samples the carrier WAV offers.
            channels = CapacityScanner.scan_audio_channels(carrier)
            # Show the capacity-vs-payload-size report before committing to the run.
            if CapacityScanner.report_and_confirm("AUDIO CARRIER", channels, payload):
                output = ask_for_path("output_stego_wav_path > ")
                AudioSteganography.hide_file_in_wav(payload, carrier, output)
            else:
                TerminalFX.log('warn', "Injection aborted by capacity check.")
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '2':
            TerminalFX.log('info', "Starting audio forensic extraction sequence...")
            stego = ask_for_path("stego_wav_path > ")
            output = ask_for_path("recovered_file_path[with real extension] > ")
            AudioSteganography.extract_file_from_wav(stego, output)
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '3':
            TerminalFX.typing("[EXIT] Closing file-in-audio module...", 0.02, 'gray')
            break
        else:
            TerminalFX.log('err', "Command not recognized.")
            time.sleep(0.8)


def submenu_video():
    """Handle the 'file-inside-video' covert visual-stream channel workflow."""
    while True:
        TerminalFX.banner()
        TerminalFX.typing("MODULE: FILE INSIDE VIDEO", 0.01, 'cyan')
        TerminalFX.separator()
        print(f"    {TerminalFX.c('green')}1){TerminalFX.c('reset')}  ::  Hide file inside a video carrier")
        print(f"    {TerminalFX.c('green')}2){TerminalFX.c('reset')}  ::  Extract file from a stego-video")
        print(f"    {TerminalFX.c('red')}3){TerminalFX.c('reset')}  ::  Return to main menu")
        TerminalFX.separator()
        TerminalFX.log('warn', "Video is re-encoded losslessly (FFV1/HuffYUV/raw); original audio is")
        TerminalFX.log('warn', "remuxed back in automatically via ffmpeg when available and present.")

        option = input(TerminalFX.prompt() + "select_module> ").strip()

        if option == '1':
            TerminalFX.log('info', "Starting video LSB injection sequence...")
            # Ask for the carrier video and the payload file to hide inside it.
            carrier = ask_for_path("carrier_video_path > ")
            payload = ask_for_path("payload_file_path > ")
            # Measure how many LSB channel-slots the carrier video offers across all its frames.
            channels = CapacityScanner.scan_video_channels(carrier)
            # Show the capacity-vs-payload-size report before committing to the
            # (potentially very slow, per-pixel) embedding pass.
            if CapacityScanner.report_and_confirm("VIDEO CARRIER", channels, payload):
                output = ask_for_path("output_stego_video_path[extension may be adjusted] > ")
                VideoSteganography.hide_file_in_video(payload, carrier, output)
            else:
                TerminalFX.log('warn', "Injection aborted by capacity check.")
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '2':
            TerminalFX.log('info', "Starting video forensic extraction sequence...")
            stego = ask_for_path("stego_video_path > ")
            output = ask_for_path("recovered_file_path[with real extension] > ")
            VideoSteganography.extract_file_from_video(stego, output)
            input(TerminalFX.c('gray') + "\n    [ENTER] to return..." + TerminalFX.c('reset'))

        elif option == '3':
            TerminalFX.typing("[EXIT] Closing file-in-video module...", 0.02, 'gray')
            break
        else:
            TerminalFX.log('err', "Command not recognized.")
            time.sleep(0.8)


def main():
    """Main entry point: run the boot intro and then the interactive menu loop."""
    intro_hacker()

    while True:
        TerminalFX.banner()
        TerminalFX.typing("MAIN MENU :: SELECT ATTACK VECTOR", 0.01, 'cyan')
        TerminalFX.separator()
        print(f"    {TerminalFX.c('green')}1){TerminalFX.c('reset')}  ::  Image inside image  (covert visual channel)")
        print(f"    {TerminalFX.c('green')}2){TerminalFX.c('reset')}  ::  File inside image   (data exfiltration)")
        print(f"    {TerminalFX.c('green')}3){TerminalFX.c('reset')}  ::  File inside audio   (covert acoustic channel)")
        print(f"    {TerminalFX.c('green')}4){TerminalFX.c('reset')}  ::  File inside video   (covert visual-stream channel)")
        print(f"    {TerminalFX.c('red')}5){TerminalFX.c('reset')}  ::  End session and wipe traces")
        TerminalFX.separator()

        option = input(TerminalFX.prompt() + "select_vector> ").strip()

        if option == '1':
            TerminalFX.typing("[LOAD] Loading vector: IMAGE_IN_IMAGE...", 0.02, 'green')
            submenu_image_in_image()
        elif option == '2':
            TerminalFX.typing("[LOAD] Loading vector: FILE_IN_IMAGE...", 0.02, 'green')
            submenu_file_in_image()
        elif option == '3':
            TerminalFX.typing("[LOAD] Loading vector: FILE_IN_AUDIO...", 0.02, 'green')
            submenu_audio()
        elif option == '4':
            TerminalFX.typing("[LOAD] Loading vector: FILE_IN_VIDEO...", 0.02, 'green')
            submenu_video()
        elif option == '5':
            TerminalFX.typing("[EXIT] Purging temporary artifacts...", 0.02, 'yellow')
            time.sleep(0.5)
            TerminalFX.typing("[OK]   Session terminated. Returning to shell.", 0.02, 'green')
            break
        else:
            TerminalFX.log('err', "Invalid vector. Retry.")
            time.sleep(0.8)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        TerminalFX.typing("\n[ABORT] User interrupt. Cleanup complete.", 0.02, 'red')
        sys.exit(0)
