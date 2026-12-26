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


def _synth_hyd_loop(base_hz: float, hiss_gain: float, seed: int, duration: float = 1.20) -> np.ndarray:
    """Seamless periodic hydraulic pump / spool flow loop (zero click at wrap)."""
    n = int(round(SAMPLE_RATE * duration))
    # Snap harmonics to exact integer cycles over the loop duration for clickless looping.
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    f0 = max(1, int(round(base_hz * duration))) / duration
    sig = np.zeros(n, dtype=np.float64)
    for k, amp, ph in ((1, 0.55, 0.0), (2, 0.34, 0.7), (3, 0.22, 1.4), (5, 0.12, 2.3), (7, 0.06, 0.4)):
        sig += amp * np.sin(2.0 * np.pi * (f0 * k) * t + ph)
    # Periodic band-limited hydraulic oil hiss via FFT spectrum synthesis (inherently seamless!).
    rng = np.random.default_rng(seed)
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    mag = np.exp(-0.5 * ((freqs - 1450.0) / 720.0) ** 2) + 0.45 * np.exp(-0.5 * ((freqs - 3200.0) / 950.0) ** 2)
    mag[0] = 0.0
    phases = rng.uniform(0.0, 2.0 * np.pi, size=freqs.shape)
    hiss = np.fft.irfft(mag * np.exp(1j * phases), n=n)
    hiss /= max(float(np.max(np.abs(hiss))), 1e-9)
    sig = 0.48 * (sig / max(float(np.max(np.abs(sig))), 1e-9)) + hiss_gain * hiss
    sig -= np.mean(sig)
    peak = float(np.max(np.abs(sig)))
    if peak > 0.0:
        sig *= 0.52 / peak
    return sig


def _synth_hyd_relief(duration: float = 0.85) -> np.ndarray:
    """Seamless high-pressure hydraulic relief valve whistle + pressurized hiss."""
    n = int(round(SAMPLE_RATE * duration))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    f_whistle = int(round(1920.0 * duration)) / duration
    whistle = (
        0.40 * np.sin(2.0 * np.pi * f_whistle * t)
        + 0.22 * np.sin(2.0 * np.pi * (2.0 * f_whistle) * t + 0.5)
    )
    rng = np.random.default_rng(0x52454C46)
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    mag = np.exp(-0.5 * ((freqs - 2600.0) / 1100.0) ** 2) + 0.55 * np.exp(-0.5 * ((freqs - 5100.0) / 1400.0) ** 2)
    mag[0] = 0.0
    hiss = np.fft.irfft(mag * np.exp(1j * rng.uniform(0.0, 2.0 * np.pi, size=freqs.shape)), n=n)
    hiss /= max(float(np.max(np.abs(hiss))), 1e-9)
    sig = 0.32 * whistle + 0.68 * hiss
    sig -= np.mean(sig)
    peak = float(np.max(np.abs(sig)))
    if peak > 0.0:
        sig *= 0.58 / peak
    return sig


def _synth_jolt(base_hz: float, seed: int, duration: float = 0.34) -> np.ndarray:
    """Heavy steel ladder-frame bump / dump-bed metallic klonk."""
    n = int(round(SAMPLE_RATE * duration))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    rng = np.random.default_rng(seed)
    sig = np.zeros(n, dtype=np.float64)
    modes = (
        (base_hz, 0.85, 0.048),
        (base_hz * 1.72, 0.62, 0.036),
        (base_hz * 2.85, 0.45, 0.025),
        (base_hz * 4.40, 0.30, 0.017),
        (base_hz * 7.10, 0.18, 0.011),
    )
    for f_hz, amp, tau in modes:
        sig += amp * np.exp(-t / tau) * np.sin(2.0 * np.pi * f_hz * t)
    # Initial metallic strike transient + secondary rattle bounce at ~55 ms.
    noise = rng.standard_normal(n)
    sig += 0.38 * noise * np.exp(-t / 0.009)
    bounce_i = int(round(0.055 * SAMPLE_RATE))
    tb = np.maximum(0.0, t - 0.055)
    bounce = np.where(np.arange(n) >= bounce_i, 0.28 * np.exp(-tb / 0.022) * np.sin(2.0 * np.pi * (base_hz * 2.2) * tb), 0.0)
    sig += bounce
    atk = max(1, int(round(0.0015 * SAMPLE_RATE)))
    sig[:atk] *= np.linspace(0.0, 1.0, atk, endpoint=False)
    fade_n = int(round(0.020 * SAMPLE_RATE))
    sig[-fade_n:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(fade_n) / fade_n))
    sig = np.tanh(sig * 0.90)
    peak = float(np.max(np.abs(sig)))
    if peak > 0.0:
        sig *= 0.78 / peak
    return sig


AUDIO_FILES = (
    'g350d_horn.wav',
    'g350d_park.wav',
    'g350d_hyd_raise.wav',
    'g350d_hyd_lower.wav',
    'g350d_hyd_relief.wav',
    'g350d_jolt_1.wav',
    'g350d_jolt_2.wav',
)


def generate_audio(dst_dir: Path) -> tuple[Path, ...]:
    dst = Path(dst_dir)
    dst.mkdir(parents=True, exist_ok=True)
    outputs = (
        ('g350d_horn.wav', _synth_horn()),
        ('g350d_park.wav', _synth_park()),
        ('g350d_hyd_raise.wav', _synth_hyd_loop(185.0, 0.45, 0x48594452, 1.20)),
        ('g350d_hyd_lower.wav', _synth_hyd_loop(142.0, 0.55, 0x4859444C, 1.20)),
        ('g350d_hyd_relief.wav', _synth_hyd_relief(0.85)),
        ('g350d_jolt_1.wav', _synth_jolt(96.0, 0x4A4F4C31, 0.32)),
        ('g350d_jolt_2.wav', _synth_jolt(78.0, 0x4A4F4C32, 0.36)),
    )
    paths = []
    for name, samples in outputs:
        p = dst / name
        _write_wav_mono16(p, samples)
        paths.append(p)
    return tuple(paths)
