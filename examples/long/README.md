# Long videos

[Project README](../../README.md)

A storyboard describes the camera work, action and sound for each shot. Blender renders a proxy video for the entire timeline. GPT Image uses the opening composition of each shot to generate a photorealistic reference image. MiniMax H3 generates the video in five-second segments. The final `video.mp4` is **1344 × 768 at 24 fps**.

## Quick Start

Run this command from the repository root to render the proxy video.

```bash
python -m inference.generate_long \
  --program examples/long/airshow.json --proxy-only \
  --output outputs/airshow
```

Review `outputs/airshow/proxy.mp4`, then continue in the same output directory. To generate the video in one run, skip the first command and omit `--resume` below.

```bash
python -m inference.generate_long \
  --program examples/long/airshow.json --resume \
  --text-device cuda:0 --generation-device cuda:1 \
  --output outputs/airshow
```

- Follow the [installation instructions](../../README.md#quick-start). Add Blender 4.5 to `PATH` or set `CVM_BLENDER` to the executable. Set `--model-root` or `CVM_MODEL_ROOT` to the directory containing the H3 weights.
- H3 uses the first two visible GPUs by default. GPU 0 encodes the text and GPU 1 runs the VAE. After encoding, the text encoder moves back to the CPU. During denoising, GPU 1 runs the first 25 transformer blocks and GPU 0 runs the last 25. Use `CUDA_VISIBLE_DEVICES` to select physical GPUs. The device numbers in the command refer to their positions in that list.
- By default, the program uses your Codex session to generate reference images. Sign in to Codex or select another backend with `--image-backend`. To supply your own images, pass `--reference-image` once, followed by one file per shot in shot order. With `--program` and your own images, the entire workflow runs locally.
- To resume an interrupted run, use the same inputs and add `--resume`. The output directory retains `program.json`, `opening-*.png`, and each segment’s prompts, seed and `clip-*.mp4` file. Use a new directory if you change the storyboard, input files or seed.

## Eight 60-second storyboards

| Storyboard | What to check | Shot durations |
| --- | --- | --- |
| [Formation flying](airshow.json) | Aircraft crossing paths and changing formation | 60 s |
| [Four-car convoy](convoy.json) | The order of the cars and the timing of each pass | 60 s |
| [Three-cup trick](cups.json) | Which cup hides the ball as the cups change places | 60 s |
| [Six dancers](dance.json) | Formation changes and synchronization with the beat | 60 s |
| [Air hockey](hockey.json) | Puck strikes, rebounds and stops | 3 × 20 s |
| [Parasol dance](parasol.json) | Which dancer opens or closes a parasol and in what order | 3 × 20 s |
| [Dog agility relay](agility.json) | Alternating starts, jumps over obstacles and tunnel exits | 3 × 20 s |
| [Giant cat on a miniature set](giant.json) | Camera angles, relative scale and spatial relationships | 10 / 10 / 5 / 10 / 10 / 15 s |

## Custom storyboards

```bash
python -m inference.generate_long \
  --prompt "Fixed overhead shot of a wooden table. A red ball rolls from left to right. At 4 seconds it hits a stationary blue ball and stops. The blue ball rolls to the right and falls off the edge of the table at 9 seconds." \
  --seconds 10 --proxy-only --output outputs/billiards
```

With `--prompt`, Codex writes a [storyboard with keyframes](../../prompts/long_video.md). The default duration is 60 seconds. Set `--seconds` to any positive multiple of 5. The program parses the response as JSON. Blender runs only the rendering code in this repository. To revise the storyboard, copy the exported `program.json` to a new location, edit it and pass it to `--program`.

### Use an existing proxy video

Set `"scene": "external"` in the storyboard. Keep the top-level `setting` and `sound` fields and the `opening`, `camera` and `actions` fields for each shot. Pass the proxy to `--code-video` as a **7:4 MP4 at 24 fps** with the same duration as the storyboard.

Optionally, pass a JSON file to `--tracks`. It must contain an array with one object per frame. Each object maps subject names to five values in order, `[center_x, center_y, horizontal_radius, vertical_radius, confidence]`. For example, `{"ball": [0.5, 0.4, 0.03, 0.05, 1.0]}` describes a ball in one frame.

The origin is the top-left corner. Normalize horizontal values by frame width and vertical values by frame height. Without tracks, the program estimates regions of motion from changes between proxy frames.

## Native H3 baseline

```bash
python -m inference.generate_long \
  --program outputs/airshow/program.json --native \
  --reference-image outputs/airshow/opening-*.png \
  --text-device cuda:0 --generation-device cuda:1 \
  --output outputs/airshow-native
```

Both runs use the same storyboard, opening images, per-segment seeds and 49 denoising steps. Within a shot, each run reads the last 22 frames of its own previous segment and uses the final frame as the first frame of the next segment. The duplicate frame is removed on export. Each cut resets the history.

During early denoising steps, the guided run uses the proxy video as a reference and adjusts H3’s predictions based on motion and spatial layout. Later steps drop these constraints so H3 can refine textures and lighting. The `--native` run keeps the opening images and its own frame history. H3 receives no proxy video or tracks in this mode.
