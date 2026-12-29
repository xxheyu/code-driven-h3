"""Shot-aware long video generation with MiniMax H3."""

from cvm import FPS, FRAMES, HD_SIZE, NATIVE_STEPS as STEPS, VISIBLE

WIDTH, HEIGHT = HD_SIZE
SECONDS = VISIBLE // FPS
HISTORY = 22  # One 17-frame VAE chunk and a five-frame tail.

__all__ = ["FPS", "FRAMES", "WIDTH", "HEIGHT", "VISIBLE", "STEPS", "SECONDS", "HISTORY"]
