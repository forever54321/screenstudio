import numpy as np


def noise_gate(audio_data, threshold=0.02):
    """Apply a simple noise gate. Silence samples below threshold."""
    result = audio_data.copy()
    mask = np.abs(result) < threshold
    result[mask] = 0
    return result


def normalize_volume(audio_data, target_peak=0.9):
    """Normalize audio to target peak level."""
    if audio_data.size == 0:
        return audio_data
    current_peak = np.max(np.abs(audio_data))
    if current_peak == 0:
        return audio_data
    return audio_data * (target_peak / current_peak)


def fade_in(audio_data, sample_rate, duration=0.5):
    """Apply fade-in effect."""
    num_samples = int(sample_rate * duration)
    num_samples = min(num_samples, len(audio_data))
    fade = np.linspace(0, 1, num_samples)
    result = audio_data.copy()
    if result.ndim == 2:
        result[:num_samples] *= fade[:, np.newaxis]
    else:
        result[:num_samples] *= fade
    return result


def fade_out(audio_data, sample_rate, duration=0.5):
    """Apply fade-out effect."""
    num_samples = int(sample_rate * duration)
    num_samples = min(num_samples, len(audio_data))
    fade = np.linspace(1, 0, num_samples)
    result = audio_data.copy()
    if result.ndim == 2:
        result[-num_samples:] *= fade[:, np.newaxis]
    else:
        result[-num_samples:] *= fade
    return result


def adjust_volume(audio_data, gain_db=0):
    """Adjust volume by dB amount."""
    gain = 10 ** (gain_db / 20.0)
    result = audio_data * gain
    return np.clip(result, -1.0, 1.0)
