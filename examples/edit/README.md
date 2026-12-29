# Video editing

[Project README](../../README.md)

## Quick Start

Install the dependencies listed in the [project’s Quick Start](../../README.md#quick-start). Run the following commands from the repository root. This example pairs a two-car race with its [edit program](race.py).

```bash
curl -fLsS --create-dirs --max-time 90 \
  https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/race/original.mp4 \
  -o inputs/edit/race/original.mp4

python -m inference.edit_video --source inputs/edit/race/original.mp4 \
  --program examples/edit/race.py --proxy-only --output outputs/race-plan
```

Compare `inputs/edit/race/original.mp4` with `outputs/race-plan/proxy.mp4`. Then run MiniMax H3 locally to apply the edit. H3 uses the first two visible GPUs by default. Set `--model-root` or `CVM_MODEL_ROOT` to the directory containing the H3 weights.

```bash
python -m inference.edit_video --source inputs/edit/race/original.mp4 \
  --program outputs/race-plan/program.py --output outputs/race-edit
```

## Source clips and edit programs

The [Hugging Face dataset](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/tree/main/edit) stores each source clip at `edit/<scene>/original.mp4`. Click a scene name to download the clip, or replace `race` in all paths in the commands above with the corresponding program name, without the `.py` extension. For example, use `impact` for the billiard ball collision.

| Source clip | Edit program | Source clip | Edit program |
| --- | --- | --- | --- |
| [Two-car race](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/race/original.mp4) | [race.py](race.py) | [Billiard ball collision](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/impact/original.mp4) | [impact.py](impact.py) |
| [Dye diffusion](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/dye/original.mp4) | [dye.py](dye.py) | [Trampoline jump](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/flight/original.mp4) | [flight.py](flight.py) |
| [Basketball](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/court/original.mp4) | [court.py](court.py) | [Speed skating](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/ice/original.mp4) | [ice.py](ice.py) |
| [Runner](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/runner/original.mp4) | [runner.py](runner.py) | [Warning lights](https://huggingface.co/datasets/xxlucas/Code-driven-H3-videos/resolve/main/edit/signal/original.mp4) | [signal.py](signal.py) |

## Generate an edit program from a prompt

The examples above use `--program` to load a saved edit program. To describe your own edit, [set up Codex](../../README.md#3-set-up-codex) and pass your instructions to `--prompt`. Codex writes the edit program. The local renderer then produces the proxy video for H3.

```bash
python -m inference.edit_video --source inputs/edit/race/original.mp4 \
  --prompt "Keep the original overhead tracking shot and both lanes. At 2 seconds the blue car draws level with the red car, then pulls half a car length ahead and holds that lead until the end." \
  --output outputs/race-prompt
```

- Add `--proxy-only` to stop before H3 runs. Check the positions, occlusion and timing in the proxy video. You can edit the exported `program.py` and pass it to `--program` on the next run.
- Use `--native` for the native H3 baseline. Pass the same `--program` and `--seed` to both runs to keep the H3 prompt and noise seed identical. Use a new output directory for each run.

## Outputs and limitations

H3 generates `video.mp4` in 49 denoising steps. The file includes audio from the model. The source clip is the only reference for appearance.

| File | Contents |
| --- | --- |
| `prompt.txt` | The prompt sent to H3 |
| `proxy.mp4` | A preview of the control maps on a black background |
| `motion.json` | Control parameters for each frame |

During inference, H3 uses the uncompressed control maps in memory. This preserves the source frame numbers encoded in the RGB channels, which video compression could otherwise distort.

| Edit | Example programs |
| --- | --- |
| Reverse or freeze part of a scene, or control subjects independently | [Dye diffusion](dye.py), [Trampoline jump](flight.py), [Dumbbell presses](press.py), [Reversing car](car.py) |
| Change a path, duplicate a subject or mirror its motion | [Two-car race](race.py), [Cyclist](echo.py), [Speed skating](ice.py) |
| Change a collision, add a ball or remove one | [Billiard ball collision](impact.py), [Basketball](court.py), [Ball removal](table.py) |
| Edit colors, stripes, text or lighting | [Runner](runner.py), [Dance trio](trio.py), [Cyclist behind a pillar](pillar.py), [Boat hull and reflection](harbor.py), [Box label](label.py), [Warning lights](signal.py) |

Each of the 16 programs is calibrated to its own source clip. [Eight clips are available for download](#source-clips-and-edit-programs). See the [program definitions](../../cvm/edit/program.py) and [prompt for generating edit programs](../../cvm/edit/compile.py) for the supported operations and parameters.
