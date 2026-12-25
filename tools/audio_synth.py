"""Deterministic procedural WAV synthesis for G 350 d horn and parking brake."""
from pathlib import Path
import wave
import numpy as np

SAMPLE_RATE = 22050


def _write_wav_mono16(path: Path, samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    pcm = np.clip(np.rint(samples * 32767.0), -32768, 32767).astype('<i2')
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _synth_horn(sample_rate: int = SAMPLE_RATE, duration: float = 1.35) -> np.ndarray:
    """Dual-tone Mercedes-Benz horn (F4 349.23 Hz + A4 440.00 Hz) with brass harmonics."""
    n = int(round(sample_rate * duration))
    t = np.arange(n, dtype=np.float64) / sample_rate

    # Subtle diaphragm pressure bloom on attack (~+1.4% settling over 35 ms).
    pitch_mult = 1.0 + 0.014 * np.exp(-t / 0.014)
    phase_scale = 2.0 * np.pi * np.cumsum(pitch_mult) / sample_rate

    harmonics = (
        (1, 1.00, 0.00),
        (2, 0.64, 0.35),
        (3, 0.42, 0.90),
        (4, 0.25, 1.45),
        (5, 0.14, 2.10),
        (6, 0.07, 2.75),
    )

    sig = np.zeros(n, dtype=np.float64)
    for base_hz, weight, phase_off in ((349.23, 0.54, 0.0), (440.00, 0.46, 0.6)):
        voice = np.zeros(n, dtype=np.float64)
        for k, amp, ph in harmonics:
            # Slight upper-harmonic brilliance swell during steady sustain.
            h_env = 1.0 - 0.15 * np.exp(-t / 0.025) if k >= 3 else 1.0
            voice += amp * h_env * np.sin(base_hz * k * phase_scale + ph + phase_off)
        sig += weight * voice

    # Gentle brass horn-flare saturation for warm body without harsh clipping.
    sig = np.tanh(sig * 0.72)

    # 18 ms fast attack, steady body, 110 ms smooth raised-cosine release.
    env = np.ones(n, dtype=np.float64)
    attack_n = int(round(0.018 * sample_rate))
    release_n = int(round(0.110 * sample_rate))
    env[:attack_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(attack_n) / attack_n))
    env[-release_n:] = 0.5 * (1.0 + np.cos(np.pi * np.arange(release_n) / release_n))

    sig *= env
    sig -= np.mean(sig) * env
    peak = float(np.max(np.abs(sig)))
    if peak > 0.0:
        sig *= 0.72 / peak
    return sig


def _synth_park(sample_rate: int = SAMPLE_RATE, duration: float = 0.26) -> np.ndarray:
    """Crisp 4-tooth mechanical handbrake ratchet click with exponential decay."""
    n = int(round(sample_rate * duration))
    sig = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(0x47333530)

    # Four mechanical ratchet teeth engaging across 0.26 s.
    clicks = (
        (0.010, 0.82, 0.98),
        (0.066, 0.90, 1.02),
        (0.124, 0.95, 1.05),
        (0.184, 1.00, 0.94),
    )
    modes_hz = (340.0, 1480.0, 2650.0, 4120.0, 5850.0, 7420.0)
    mode_amps = (0.35, 0.52, 0.44, 0.34, 0.22, 0.14)
    mode_taus = (0.012, 0.014, 0.010, 0.008, 0.006, 0.0045)

    for start_s, gain, pitch in clicks:
        idx0 = int(round(start_s * sample_rate))
        seg_n = min(int(round(0.065 * sample_rate)), n - idx0)
        if seg_n <= 0:
            continue
        t = np.arange(seg_n, dtype=np.float64) / sample_rate

        click = np.zeros(seg_n, dtype=np.float64)
        for f_hz, amp, tau in zip(modes_hz, mode_amps, mode_taus):
            click += amp * np.exp(-t / tau) * np.sin(2.0 * np.pi * f_hz * pitch * t)

        # Short metallic impact burst (high-passed deterministic noise).
        noise = rng.standard_normal(seg_n)
        hp_noise = np.empty_like(noise)
        hp_noise[0] = noise[0]
        hp_noise[1:] = noise[1:] - 0.82 * noise[:-1]
        click += 0.42 * hp_noise * np.exp(-t / 0.0032)

        # 0.6 ms sharp attack to eliminate step aliasing.
        atk = max(1, int(round(0.0006 * sample_rate)))
        click[:atk] *= np.linspace(0.0, 1.0, atk, endpoint=False)
        sig[idx0:idx0 + seg_n] += gain * click

    # Gentle tail fade over last 12 ms so buffer terminates cleanly at zero.
    fade_n = int(round(0.012 * sample_rate))
    sig[-fade_n:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(fade_n) / fade_n))

    peak = float(np.max(np.abs(sig)))
    if peak > 0.0:
        sig *= 0.78 / peak
    return sig


def generate_audio(dst_dir: Path) -> tuple[Path, Path]:
    dst = Path(dst_dir)
    dst.mkdir(parents=True, exist_ok=True)
    horn_path = dst / 'g350d_horn.wav'
    park_path = dst / 'g350d_park.wav'
    _write_wav_mono16(horn_path, _synth_horn())
    _write_wav_mono16(park_path, _synth_park())
    return horn_path, park_path
