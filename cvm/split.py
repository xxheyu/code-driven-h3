"""Explicit H3 transformer residency on two GPUs during denoising."""

from contextlib import contextmanager, ExitStack

import torch


@contextmanager
def split_transformer(transformer, first, second):
    from accelerate.utils import send_to_device

    blocks = transformer.transformer_blocks
    if len(blocks) != 50:
        raise ValueError(f"Expected 50 MiniMax H3 blocks, found {len(blocks)}")
    split = len(blocks) // 2

    # Each block gets the same time embeddings, modality indices and RoPE
    # pair. Transfer these once per step, together with the boundary state.
    shared = None

    def to_second(block, args):
        nonlocal shared
        state, *inputs = args
        if block is blocks[split]:
            shared = send_to_device(inputs, second)
        return (state.to(second), *shared)

    def to_heads(block, args, state):
        nonlocal shared
        shared = None
        return state.to(first)

    with ExitStack() as stack:
        # Return the stack to host memory before VAE decode and the next prompt.
        stack.callback(torch.cuda.empty_cache)
        stack.callback(transformer.cpu)
        for part in transformer.children():
            if part is not blocks:
                part.to(first)
        for i, block in enumerate(blocks):
            block.to(first if i < split else second)
            if i >= split:
                stack.enter_context(block.register_forward_pre_hook(to_second))
        stack.enter_context(blocks[-1].register_forward_hook(to_heads))
        yield
