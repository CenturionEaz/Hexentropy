"""
hexentropy.audio
~~~~~~~~~~~~~~~~
100% procedural sound synthesis and generative ambient music.
Generates all sound effects and music loops in real-time using NumPy
and pygame.sndarray (no external audio files).
Features safe fallbacks for headless CI environments.
"""

from __future__ import annotations
import math
from typing import Optional, Dict
import numpy as np
import pygame


class ProceduralAudioEngine:
    """
    Synthesizes SFX and ambient music procedurally via mathematical waveforms.
    Automatically disables sound gracefully in headless environments.
    """

    SAMPLE_RATE = 44100

    def __init__(self, master_volume: float = 0.8, sfx_volume: float = 0.8, music_volume: float = 0.5, muted: bool = False):
        self.master_volume = master_volume
        self.sfx_volume = sfx_volume
        self.music_volume = music_volume
        self.muted = muted
        self.enabled = False
        self.sfx_cache: Dict[str, pygame.mixer.Sound] = {}
        self.music_channel: Optional[pygame.mixer.Channel] = None
        self.ambient_sound: Optional[pygame.mixer.Sound] = None

        self._init_mixer()

    def _init_mixer(self) -> None:
        """Safely attempt to initialize pygame.mixer."""
        try:
            if not pygame.mixer.get_init():
                # 44.1kHz, 16-bit signed, stereo (2 channels), 512 buffer for low latency
                pygame.mixer.pre_init(self.SAMPLE_RATE, -16, 2, 512)
                pygame.mixer.init()
            self.enabled = True
            pygame.mixer.set_num_channels(16)
            self.music_channel = pygame.mixer.Channel(0)
            self._prebake_sfx()
            self._generate_ambient_loop()
        except Exception:
            # Fallback for systems without audio hardware / CI runners
            self.enabled = False

    def _make_sound(self, samples: np.ndarray) -> Optional[pygame.mixer.Sound]:
        """Convert a 1D float numpy array in [-1.0, 1.0] to a pygame Sound object."""
        if not self.enabled:
            return None
        # Clip and convert to 16-bit signed integers
        clipped = np.clip(samples, -1.0, 1.0)
        int16_samples = (clipped * 32767.0).astype(np.int16)

        # Adapt to active mixer channels (mono vs stereo)
        init_info = pygame.mixer.get_init()
        channels = init_info[2] if init_info else 2
        if channels == 2 and int16_samples.ndim == 1:
            int16_samples = np.column_stack([int16_samples, int16_samples])
        elif channels == 1 and int16_samples.ndim == 2:
            int16_samples = int16_samples[:, 0]

        return pygame.sndarray.make_sound(int16_samples)

    def _prebake_sfx(self) -> None:
        """Pre-synthesize reusable sound effects to minimize runtime latency."""
        if not self.enabled:
            return

        sr = self.SAMPLE_RATE

        # 1. Move Blip: 0.08s soft sine glide (480Hz -> 680Hz)
        t = np.linspace(0, 0.08, int(sr * 0.08), endpoint=False)
        freq = np.linspace(480, 680, len(t))
        phase = 2 * np.pi * np.cumsum(freq) / sr
        envelope = np.exp(-t * 35.0)
        move_samples = np.sin(phase) * envelope * 0.4
        self.sfx_cache["move"] = self._make_sound(move_samples)

        # 2. Crack Warning: 0.12s gritty high-frequency glitch
        t_crack = np.linspace(0, 0.12, int(sr * 0.12), endpoint=False)
        noise = (np.random.rand(len(t_crack)) * 2.0 - 1.0) * 0.3
        fm = np.sin(2 * np.pi * 900 * t_crack + 3.0 * np.sin(2 * np.pi * 120 * t_crack))
        envelope = np.exp(-t_crack * 25.0)
        crack_samples = (fm * 0.4 + noise) * envelope * 0.5
        self.sfx_cache["crack"] = self._make_sound(crack_samples)

        # 3. Wall Collapse: 0.45s heavy resonant sub-rumble + noise burst
        t_coll = np.linspace(0, 0.45, int(sr * 0.45), endpoint=False)
        sub = np.sin(2 * np.pi * np.linspace(90, 35, len(t_coll)) * t_coll)
        noise = (np.random.rand(len(t_coll)) * 2.0 - 1.0) * 0.6
        envelope = np.exp(-t_coll * 8.0)
        coll_samples = (sub * 0.7 + noise * 0.4) * envelope * 0.8
        self.sfx_cache["collapse"] = self._make_sound(coll_samples)

        # 4. Wall Dissolve: 0.3s bright crystalline chime
        t_diss = np.linspace(0, 0.30, int(sr * 0.30), endpoint=False)
        sine1 = np.sin(2 * np.pi * 659.25 * t_diss)  # E5
        sine2 = np.sin(2 * np.pi * 987.77 * t_diss)  # B5
        sine3 = np.sin(2 * np.pi * 1318.51 * t_diss) # E6
        envelope = np.exp(-t_diss * 12.0)
        diss_samples = (sine1 * 0.4 + sine2 * 0.3 + sine3 * 0.3) * envelope * 0.5
        self.sfx_cache["dissolve"] = self._make_sound(diss_samples)

        # 5. Resource Pickup: 0.15s warm major triad arpeggio
        t_res = np.linspace(0, 0.18, int(sr * 0.18), endpoint=False)
        n_seg = len(t_res) // 3
        freqs = [523.25, 659.25, 783.99] # C5, E5, G5
        res_samples = np.zeros(len(t_res))
        for idx, f in enumerate(freqs):
            start = idx * n_seg
            end = start + n_seg if idx < 2 else len(t_res)
            st = t_res[start:end] - t_res[start]
            res_samples[start:end] = np.sin(2 * np.pi * f * st) * np.exp(-st * 20.0)
        self.sfx_cache["resource"] = self._make_sound(res_samples * 0.45)

        # 6. Ability Trigger: 0.35s harmonic energy whoosh
        t_ab = np.linspace(0, 0.35, int(sr * 0.35), endpoint=False)
        f_ab = np.linspace(220, 880, len(t_ab))
        phase_ab = 2 * np.pi * np.cumsum(f_ab) / sr
        env_ab = np.sin(np.pi * (t_ab / 0.35)) ** 2
        ab_samples = (np.sin(phase_ab) + 0.3 * np.sin(phase_ab * 2)) * env_ab * 0.6
        self.sfx_cache["ability"] = self._make_sound(ab_samples)

        # 7. Player Hurt: 0.25s harsh square distortion
        t_hurt = np.linspace(0, 0.25, int(sr * 0.25), endpoint=False)
        sq = np.sign(np.sin(2 * np.pi * 110 * t_hurt))
        env_hurt = np.exp(-t_hurt * 15.0)
        self.sfx_cache["hurt"] = self._make_sound(sq * env_hurt * 0.5)

    def _generate_ambient_loop(self) -> None:
        """
        Synthesizes an 8-second generative ambient cyber drone loop
        using slow evolving layered pad harmonics.
        """
        if not self.enabled:
            return

        sr = self.SAMPLE_RATE
        duration = 8.0
        n_samples = int(sr * duration)
        t = np.linspace(0, duration, n_samples, endpoint=False)

        # Base chords (D minor ambient fifths: D2 73.4Hz, A2 110Hz, D3 146.8Hz, F3 174.6Hz)
        frequencies = [73.42, 110.0, 146.83, 174.61, 220.0]
        drone = np.zeros(n_samples)

        for i, freq in enumerate(frequencies):
            # Slow LFO detune and amplitude flutter
            lfo = 0.5 + 0.5 * np.sin(2 * np.pi * (0.25 + i * 0.1) * t)
            harm = np.sin(2 * np.pi * freq * t)
            drone += harm * lfo * (0.35 / len(frequencies))

        # Gentle fade in and fade out at boundary for clean loop
        fade_len = int(sr * 0.5)
        fade_in = np.linspace(0, 1, fade_len)
        fade_out = np.linspace(1, 0, fade_len)
        drone[:fade_len] *= fade_in
        drone[-fade_len:] *= fade_out

        self.ambient_sound = self._make_sound(drone * 0.6)

    def start_music(self) -> None:
        """Start playing ambient generative music loop continuously."""
        if not self.enabled or self.muted or not self.ambient_sound:
            return
        effective_vol = self.master_volume * self.music_volume
        if self.music_channel:
            self.music_channel.set_volume(effective_vol)
            self.music_channel.play(self.ambient_sound, loops=-1)

    def stop_music(self) -> None:
        if self.enabled and self.music_channel:
            self.music_channel.stop()

    def play_sfx(self, name: str) -> None:
        """Play a pre-baked sound effect."""
        if not self.enabled or self.muted:
            return
        sound = self.sfx_cache.get(name)
        if sound:
            effective_vol = self.master_volume * self.sfx_volume
            sound.set_volume(effective_vol)
            sound.play()

    def set_volume(self, master: float, sfx: float, music: float) -> None:
        self.master_volume = max(0.0, min(1.0, master))
        self.sfx_volume = max(0.0, min(1.0, sfx))
        self.music_volume = max(0.0, min(1.0, music))
        if self.music_channel:
            effective_vol = 0.0 if self.muted else (self.master_volume * self.music_volume)
            self.music_channel.set_volume(effective_vol)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.music_channel:
            effective_vol = 0.0 if self.muted else (self.master_volume * self.music_volume)
            self.music_channel.set_volume(effective_vol)
        if self.muted:
            self.stop_music()
        else:
            self.start_music()
        return self.muted
