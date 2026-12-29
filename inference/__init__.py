"""Command-line entry points for scene, reference-image and video generation."""

from cvm import GENERATION_DEVICE, TEXT_DEVICE


def add_devices(parser):
    parser.add_argument(
        "--text-device",
        default=TEXT_DEVICE,
        help="Text encoder device (default: %(default)s)",
    )
    parser.add_argument(
        "--generation-device",
        default=GENERATION_DEVICE,
        help="VAE and output device (default: %(default)s)",
    )
