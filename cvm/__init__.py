WIDTH, HEIGHT, FPS, FRAMES = 960, 544, 24, 124
STEPS, KEEP_STEPS, SEED = 20, 5, 42
# The HD workflows use five displayed seconds and the native H3 schedule.
HD_SIZE, VISIBLE, NATIVE_STEPS = (1344, 768), 5 * FPS, 49
TEXT_DEVICE, GENERATION_DEVICE = "cuda:0", "cuda:1"
PROGRAM_MODEL = "gpt-6.3-astra"
IMAGE_MODEL = "openai/gpt-image-2"


def check_video(path, *, audio=False, allow_540p=False):
    import json
    import subprocess
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_streams",
        "-of", "json", str(path)]))
    videos = [s for s in info["streams"] if s["codec_type"] == "video"]
    sounds = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if len(videos) != 1 or len(sounds) != int(audio):
        raise ValueError(f"Unexpected video/audio streams in {path}")
    stream = videos[0]
    from fractions import Fraction
    heights = (540, HEIGHT) if allow_540p else (HEIGHT,)
    if (stream["width"] != WIDTH or stream["height"] not in heights
            or int(stream["nb_read_frames"]) != FRAMES or Fraction(stream["avg_frame_rate"]) != FPS):
        sizes = " or ".join(f"{WIDTH}x{h}" for h in heights)
        raise ValueError(f"Expected {sizes}, {FRAMES} frames at {FPS} FPS: {path}")
    if stream["codec_name"] != "h264" or stream["pix_fmt"] != "yuv420p":
        raise ValueError(f"Expected H.264/yuv420p: {path}")
