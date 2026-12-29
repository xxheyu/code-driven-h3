<h1 align="center">
  <img src="assets/code-driven-h3.svg" width="100%" alt="Code-driven H3">
</h1>

<p align="center">
  <a href="https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos"><img src="assets/badges/hugging-face.svg" height="36" alt="Hugging Face"></a>
  <a href="https://xxheyu.github.io/code-driven-h3/"><img src="assets/badges/blog.svg" height="36" alt="Blog"></a>
  <a href="https://github.com/xxheyu/code-driven-h3/"><img src="assets/badges/github.svg" height="36" alt="GitHub"></a>
</p>

<p align="center">
  <strong>Code-driven denoising for precise control in MiniMax H3.</strong>
</p>

<p align="center">
  <a href="https://xxheyu.github.io/code-driven-h3/#introduction">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="assets/demo-still.webp">
      <img src="assets/demo.webp" width="100%" alt="MiniMax H3 (top) and Code-driven H3 (bottom) at matching moments in a two-car race, a three-cup trick and a chair dodge. Open the interactive demos.">
    </picture>
  </a>
</p>

| [Two-car race · 1.50 s ↗](https://xxheyu.github.io/code-driven-h3/#edit/race/36) | [Three-cup trick · 59.50 s ↗](https://xxheyu.github.io/code-driven-h3/#long/cups/1428) | [Chair dodge · 4.42 s ↗](https://xxheyu.github.io/code-driven-h3/#action/chair/106) |
| :--- | :--- | :--- |
| Has the blue car overtaken the red car by the 1.5-second mark? | Is the copper cup still in the air when the red ball appears? | Does the punch pass between the fighter’s shoe and the seat? |

Code-driven H3 lets you control motion, timing and camera paths in [MiniMax H3](https://huggingface.co/MiniMaxAI/MiniMax-H3) without additional training. **Local denoising guidance** helps H3 follow the proxy video as it renders the final scene.

## Quick Start

### 1. Proxy Video Example

With Python 3.10, install the dependencies and run the example.

```bash
python -m pip install numpy pillow av opencv-python-headless==4.11.0.86
python -m examples.preview_race
```

Open `outputs/race-preview.mp4` to watch the **five-second proxy video**. Two bright silhouettes on a black background show the target positions. Dimmer areas mark the cars’ original positions. The terminal shows the center of each car at frames 36, 84 and 119.

![Planned positions at frames 36, 84 and 119. Blue leads, red takes the lead, then the cars finish side by side.](assets/race.svg)

*Each percentage marks the center of a car, measured from the left edge of the frame.*

In [race.py](examples/edit/race.py), change `[36, 65]` to `[36, 45]` for the lower lane and rerun the example. At frame 36, the blue car’s lead shrinks from 35% to 15% of the frame width.

### 2. Set up MiniMax H3

```bash
conda create -n code-h3 -c conda-forge python=3.10 "ffmpeg[version='>=6',build='gpl_*']" -y
conda activate code-h3
python -m pip install torch==2.7.0 torchvision==0.22.0 torchaudio==2.7.0 \
  --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt
python download_h3.py --output models/MiniMax-H3-ref2va
```

If you already have the weights locally, set `CVM_MODEL_ROOT` to their directory and skip the download. By default, `cuda:0` encodes the text and `cuda:1` handles the VAE and output. Once text encoding finishes, both GPUs share the denoising workload. To run on a single GPU with enough memory, set both `--text-device` and `--generation-device` to `cuda:0`.

### 3. Set up Codex

Skip this step if you’re using an existing edit program. To generate programs or reference images online, choose one of the following sign-in methods.

To use your **ChatGPT account**, install the [Codex CLI](https://github.com/openai/codex) with npm and sign in with ChatGPT. On a headless server, use [`codex login --device-auth`](https://learn.chatgpt.com/docs/auth) in place of `codex login`.

```bash
npm install -g @openai/codex
codex login
codex login status
export CVM_CODEX_AUTH=chatgpt CVM_PROGRAM_BACKEND=codex CVM_REFERENCE_BACKEND=codex
```

To use an **OpenAI API key**, [create a key](https://platform.openai.com/api-keys) and paste it when prompted.

```bash
python -m pip install -r requirements-openai.txt
read -rsp "OpenAI API key " OPENAI_API_KEY
printf '\n'
export OPENAI_API_KEY
export CVM_CODEX_AUTH=api CVM_PROGRAM_BACKEND=openai CVM_REFERENCE_BACKEND=openai
```

With either method, the `--prompt` option for video editing and long videos requires the Codex CLI. Install it with `npm install -g @openai/codex` if needed. Online services may receive your prompts and sampled frames. See the [configuration options](.env.example) for details.

## Video editing

The source clip provides the appearance. A separate control map marks which regions to change and which to preserve. [Local denoising guidance](cvm/edit/h3.py) adjusts the two regions separately so the subject follows the specified path while the camera retains its original motion.

After installing the Python dependencies and FFmpeg, download the [five-second race clip](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/race/original.mp4) from [Hugging Face](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/tree/main/edit) and run the [matching edit program](examples/edit/race.py) to preview the edit.

```bash
curl -fLsS --create-dirs --max-time 90 \
  https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/race/original.mp4 \
  -o inputs/edit/race/original.mp4

python -m inference.edit_video --source inputs/edit/race/original.mp4 \
  --program examples/edit/race.py --proxy-only --output outputs/race-plan
```

Compare the source clip with `outputs/race-plan/proxy.mp4` and check the target positions in `motion.json`. The blue car leads at 1.5 seconds, the red car passes at 3.5 seconds and they finish side by side. Once the H3 weights are ready, render the edit locally.

```bash
python -m inference.edit_video --source inputs/edit/race/original.mp4 \
  --program outputs/race-plan/program.py --output outputs/race-edit
```

Open `outputs/race-edit/video.mp4` to view the result. To compare it with native H3, add `--native` to the second command and choose a new output directory.

For your own 1344 × 768, 24 fps clip with 120 or 124 frames, supply a matching program or replace `--program examples/edit/race.py` with `--prompt "Your edit instruction"` in the preview command. The [editing guide](examples/edit/README.md) lists more source clips and programs.

## Long videos

In the last five seconds of the [three-cup trick](examples/long/cups.json), the copper cup on the right lifts and stays in the air. The blue cup in the middle then rises to reveal the red ball. The silver cup on the left stays down throughout.

Blender renders the full minute of motion first. H3 then generates five seconds at a time. Within each shot, each new segment uses the last 22 frames of the previous segment. A cut resets that history. [Motion and layout guidance](cvm/long/guidance.py) corrects drift during denoising.

Install Blender 4.5 and add it to `PATH`, or set `CVM_BLENDER` to the executable. The first command renders a local preview. The second uses the configured image backend to generate the opening photo. You can supply your own photo with `--reference-image`.

```bash
python -m inference.generate_long --program examples/long/cups.json \
  --proxy-only --output outputs/cups
python -m inference.generate_long --program examples/long/cups.json \
  --resume --output outputs/cups
```

The finished video with audio is saved to `outputs/cups/video.mp4`. The [long-video guide](examples/long/README.md) includes **8 one-minute storyboards** and covers custom storyboards, per-shot reference images, external proxies and resuming interrupted runs. The `--native` baseline uses the same opening photo and its own video history, with proxy guidance disabled.

## Complex actions

In the [chair fight](examples/action/chair.json), the seated fighter lifts a foot to dodge a punch. The fist passes between the sole of the shoe and the chair seat. The [3D rig](cvm/action/rig/) handles support, contact and collision avoidance. H3 receives motion information for the entire window. The vision encoder samples 13 pairs of poses, with both poses in each pair drawn from the same shot. The preview and final video use the same edit list to select frames.

```bash
python -m inference.generate_action --program examples/action/chair.json \
  --proxy-only --output outputs/chair
python -m inference.generate_action --program examples/action/chair.json \
  --resume --output outputs/chair
```

The first command renders an untextured 3D preview in Blender. The second can use a cast photo supplied via `--reference-image` or generate one with the configured image backend. Inspect `geometry.json` for each window and compare `proxy.mp4` with the silent final video, `video.mp4`. The [action guide](examples/action/README.md) explains how to use external motion proxies and run text-only (`--native`) and photo-only (`--photo-only`) comparisons.

## Credits and licenses

This project builds on [Code Video Model](https://github.com/code-video-model/CodeVideoModel) and [MiniMax H3](https://huggingface.co/MiniMaxAI/MiniMax-H3). See the [Apache 2.0 license](LICENSE) and [third-party notices](examples/LICENSES/THIRD_PARTY_NOTICES.md). Model weights are downloaded separately and carry their own terms.

## Citation

If you find this repository useful, please cite:

```bibtex
@misc{he2026codedrivenh3,
  author       = {He, Yu and Ma, Lichen and Liu, Luohang and Huang, Junshi},
  title        = {{Code-driven H3}},
  year         = {2026},
  month        = dec,
  howpublished = {Technical blog},
  url          = {https://xxheyu.github.io/code-driven-h3/}
}
```