"""
hexentropy.__main__
~~~~~~~~~~~~~~~~~~~
Command-line interface entry point for Hex Entropy.
Supports desktop mode, borderless always-on-top desktop widget mode (--widget),
daily challenge mode (--daily), replay viewer (--replay), and WebAssembly / pygbag (--web).
"""

from __future__ import annotations
import sys
import argparse
import asyncio

from hexentropy.config import GameConfig
from hexentropy.game import Game


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="hexentropy",
        description="Hex Entropy - Procedurally-simulated cellular hex-grid roguelike.",
    )
    parser.add_argument(
        "--widget",
        action="store_true",
        help="Run in compact, borderless, always-on-top desktop widget mode.",
    )
    parser.add_argument(
        "--daily",
        action="store_true",
        help="Launch directly into today's deterministic Daily Seed Challenge.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Specify an explicit 64-bit seed for procedural generation.",
    )
    parser.add_argument(
        "--replay",
        type=str,
        default=None,
        help="Path to a recorded replay JSON file to run alongside ghost player.",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to a custom JSON configuration file to override balance parameters.",
    )
    parser.add_argument(
        "--no-audio",
        action="store_true",
        help="Disable procedural sound synthesis and ambient music engine.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Run using asyncio cooperative loop for pygbag / WebAssembly in-browser play.",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=None,
        help="Override window width.",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=None,
        help="Override window height.",
    )
    return parser.parse_args()


async def run_async_game(game: Game) -> None:
    """Cooperative asynchronous game loop for pygbag / WebAssembly in-browser execution."""
    while game.running:
        game.handle_events()
        game.update()
        game.draw()
        game.clock.tick(game.config.target_fps)
        await asyncio.sleep(0)


def main() -> None:
    args = parse_args()

    # Load custom config if provided
    config = GameConfig.load(args.config) if args.config else GameConfig()
    if args.width:
        config.window_width = args.width
    if args.height:
        config.window_height = args.height

    game = Game(
        config=config,
        seed=args.seed,
        widget_mode=args.widget,
        daily_mode=args.daily,
        replay_path=args.replay,
        no_audio=args.no_audio,
    )

    # Detect WebAssembly (pygbag) or explicit --web flag
    is_web = args.web or sys.platform == "emscripten" or sys.platform == "wasi"

    if is_web:
        asyncio.run(run_async_game(game))
    else:
        game.run()


if __name__ == "__main__":
    main()
