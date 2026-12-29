# Complex actions

[Project README](../../README.md)

Choreograph the action and position the cameras in Blender. MiniMax H3 then uses cast photos to generate the live-action footage. Each **take** is one 141-frame H3 generation window and can contain several camera shots.

| Preset | Action | H3 takes | Frames in the final video | Cast photo order |
| --- | --- | ---: | ---: | --- |
| [hall](hall.json) | After a leg sweep and a wrist block, a flurry of strikes knocks one fighter off balance and sends him to the floor. | 5 | 190 | `hall` |
| [chair](chair.json) | A seated fighter dodges a kick, jumps with the chair and topples over. | 4 | 201 | `chair` |
| [tables](tables.json) | A fighter leaps between tables. An opponent grabs one ankle, then the other. The fighter deflects a kick and strikes back. | 5 | 212 | `mount`, `clasp`, `plank` |
| [sky](sky.json) | Two fighters trade blows in midair. One pursues the other, strikes downward and sends him into a cliff with a rising kick. | 7 | 224 | `charge`, `guard`, `dive`, `cross`, `air`, `impactwall` |

## Quick Start

Run this command from the repository root to render the proxy video.

```bash
python -m inference.generate_action \
  --program examples/action/hall.json --output outputs/action/hall \
  --proxy-only --gpu --resume
```

Review `outputs/action/hall/proxy.mp4`. Each take’s `geometry.json` lists the frames where the camera cuts. It also reports the maximum overlap between bodies and the distance between surfaces at specified contacts, both in centimeters. A positive distance means the surfaces are apart.

Run H3 in the same output directory to generate the final video.

```bash
python -m inference.generate_action \
  --program examples/action/hall.json --output outputs/action/hall \
  --gpu --resume --text-device cuda:0 --generation-device cuda:1
```

- `--gpu` controls only Blender’s Cycles renderer. It enables rendering on the visible CUDA devices. By default, Cycles runs on the CPU with 24 samples per pixel. Set `CVM_BLENDER` to the Blender executable and `CVM_MODEL_ROOT` or `--model-root` to the directory containing the H3 weights.
- By default, Codex generates each cast photo from the first frame of the take specified in `photos` and the cast description. Sign in to Codex or select another backend with `--image-backend`. To skip online image generation, pass your own photos to `--reference-image` in the order shown in the table.
- H3 uses the first two visible GPUs by default. It loads once per run and stays in memory across takes.
- The final cut is saved as `video.mp4`. Each take has its own `prompt.json` and full-length `h3.mp4`. For scenes rendered in Blender, the take directory also contains the full `proxy.mp4`. External proxies are read directly from the supplied files.
- To complete both stages in one run, omit `--proxy-only` from the first command. After an interruption, use `--resume` with the same inputs and rendering settings to skip completed takes. Use a new output directory if you change the choreography, seeds or reference images.

## Baselines

Both baselines use the same storyboard, action descriptions, per-take seeds and edit list as the guided run. Both skip Blender and online image generation.

The first command runs native H3 text-to-video generation. The second keeps the cast photos and the rules for continuing from a previous take, with motion guidance disabled.

```bash
python -m inference.generate_action \
  --program examples/action/hall.json --output outputs/action/hall-native --native

python -m inference.generate_action \
  --program examples/action/hall.json --output outputs/action/hall-photo \
  --photo-only --reference-image outputs/action/hall/photo-hall.png
```

## Use an existing proxy video

If you already have an untextured 3D animation of the motion, save this example as `serve.json`. Supply one **141-frame MP4 at 24 fps with a 7:4 aspect ratio** per take, in the order listed in `takes`. H3 needs the full length of each take, even if the final cut uses only a few frames.

```json
{
  "scene": "external",
  "looks": {"court": {"setting": "A clay tennis court in the early morning, lit from behind and to one side.", "cast": ["An adult female tennis player in a white shirt"]}},
  "photos": {"player": {"take": "serve", "opening": "The player holds a ball in her left hand and a racket in her right, with both feet behind the baseline."}},
  "takes": [
    {"name": "serve", "seed": 42, "look": "court", "photo": "player",
     "beats": [[0, "Full-body side view. The player tosses the ball, bends her knees and pushes off the ground. {65} She swings the racket and strikes the ball, lands on her left foot and follows through."]]}
  ],
  "motion": {"events": [[65, "Ball contact"]]}
}
```

```bash
python -m inference.generate_action --program serve.json \
  --code-video serve-proxy.mp4 --reference-image player.png --output outputs/action/serve
```

### Timing and motion

- Each row in `marks` pairs a frame in the take with a frame in the source motion. Frame numbers are zero-based. Omit `marks` for a one-to-one mapping.
- Each entry in `beats` specifies the source frame where a shot starts and describes its action. The first shot must start at the beginning of the take. The program uses the frame mapping to convert markers such as `{65}` to seconds within the take.
- `motion.events` marks key moments. The vision encoder samples 13 pairs of poses, favoring frames near contact. Both poses in a pair come from the same shot. H3 also receives the VAE encoding of the full motion proxy.
- `keep` sets how many of the 49 denoising steps use the proxy video. By default, H3 uses both the proxy and the cast photo for the first 39 steps. For the remaining 10 steps, the photo is the only visual reference.

### Reference images and editing

- `photo` selects the cast photo. Set `"anchor": true` to use it as the first frame. To continue from an earlier take, replace `photo` with `follow` and name that take. Frame 140 of its full output becomes the first frame of the new take.
- Each entry in `edit` names a `take` and lists the `frames` to include, in playback order. If you omit `edit` for an external scene, the final video includes every frame of every take. [tables.json](tables.json) shows how to cut to a close-up and then return to the same take. H3 generates that take only once.
- To create a new 3D scene, implement the choreography, props and camera paths in [scenes](scenes/). Register the scene and its takes in [program.py](../../cvm/action/program.py).
