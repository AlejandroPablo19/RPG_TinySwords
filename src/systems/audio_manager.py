"""Música procedural por nivel y efectos del juego."""

import math
import struct
from pathlib import Path

import pygame


SOUNDS_DIR = Path(__file__).resolve().parents[2] / "assets" / "sounds"
_LOADED_SOUNDS: list[pygame.mixer.Sound] = []
_MASTER_VOLUME = 0.65


def load_sound(filename: str) -> pygame.mixer.Sound:
    path = SOUNDS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el sonido: {path}")
    sound = pygame.mixer.Sound(str(path))
    sound.set_volume(_MASTER_VOLUME)
    _LOADED_SOUNDS.append(sound)
    return sound


def set_master_volume(volume: float) -> None:
    global _MASTER_VOLUME
    if not 0 <= volume <= 1:
        raise ValueError("El volumen debe estar entre 0 y 1.")
    _MASTER_VOLUME = volume
    for sound in _LOADED_SOUNDS:
        sound.set_volume(volume)
    pygame.mixer.music.set_volume(volume)


class AudioManager:
    def __init__(self, volume: float = 0.65):
        self.volume = volume
        self.music_channel = None
        self.music_sound = None
        self.effect_sounds = {
            "jump": self._tone((600, 780), 0.16),
            "hurt": self._tone((190, 110), 0.24),
            "pickup": self._tone((660, 880, 1100), 0.2),
            "door": self._tone((220, 330, 440), 0.45),
            "victory": self._tone((523, 659, 784, 1047), 0.9),
            "game_over": self._tone((392, 330, 262, 196), 1.0),
        }
        self.set_volume(volume)

    @staticmethod
    def _tone(frequencies: tuple[int, ...], duration: float) -> pygame.mixer.Sound:
        mixer_info = pygame.mixer.get_init()
        if mixer_info is None:
            raise RuntimeError("El mezclador de Pygame debe inicializarse primero.")
        sample_rate, sample_format, channels = mixer_info
        if sample_format != -16:
            raise RuntimeError("Los efectos requieren audio de 16 bits.")
        samples_per_note = max(1, int(sample_rate * duration / len(frequencies)))
        pcm = bytearray()
        for frequency in frequencies:
            for index in range(samples_per_note):
                time = index / sample_rate
                fade = min(1.0, index / 180, (samples_per_note - index) / 400)
                sample = int(
                    5000
                    * fade
                    * math.sin(2 * math.pi * frequency * time)
                )
                pcm.extend(struct.pack("<h", sample) * channels)
        sound = pygame.mixer.Sound(buffer=bytes(pcm))
        sound.set_volume(_MASTER_VOLUME)
        _LOADED_SOUNDS.append(sound)
        return sound

    def _music_for_level(self, level: int) -> pygame.mixer.Sound:
        sample_rate, sample_format, channels = pygame.mixer.get_init()
        if sample_format != -16:
            raise RuntimeError("La música requiere audio de 16 bits.")
        scales = (
            (262, 330, 392, 523, 392, 330, 294, 392),
            (220, 262, 330, 392, 330, 294, 262, 220),
            (294, 370, 440, 587, 440, 370, 330, 294),
            (196, 247, 294, 392, 349, 294, 247, 220),
            (262, 311, 392, 466, 523, 466, 392, 311),
        )
        melody = scales[(level - 1) % len(scales)]
        samples_per_note = sample_rate // 3
        pcm = bytearray()
        for frequency in melody:
            for index in range(samples_per_note):
                time = index / sample_rate
                fade = min(1.0, index / 500, (samples_per_note - index) / 900)
                sample = int(
                    2500 * fade * math.sin(2 * math.pi * frequency * time)
                )
                pcm.extend(struct.pack("<h", sample) * channels)
        sound = pygame.mixer.Sound(buffer=bytes(pcm))
        sound.set_volume(self.volume * 0.35)
        return sound

    def play_level_music(self, level: int) -> None:
        if level < 1:
            raise ValueError("El nivel debe ser un entero positivo.")
        if self.music_channel is not None:
            self.music_channel.stop()
        self.music_sound = self._music_for_level(level)
        self.music_channel = self.music_sound.play(loops=-1)

    def play_effect(self, name: str) -> None:
        try:
            sound = self.effect_sounds[name]
        except KeyError as error:
            raise ValueError(f"Efecto de audio desconocido: {name}") from error
        sound.play()

    def set_volume(self, volume: float) -> None:
        set_master_volume(volume)
        self.volume = volume
        if self.music_channel is not None:
            self.music_channel.set_volume(volume * 0.35)

    def stop(self) -> None:
        if self.music_channel is not None:
            self.music_channel.stop()
            self.music_channel = None
