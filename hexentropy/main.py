"""
hexentropy.main
~~~~~~~~~~~~~~~
Compatibility entry point for pygbag WebAssembly and standard execution.
"""

from __future__ import annotations
import sys
import asyncio

from hexentropy.config import GameConfig
from hexentropy.game import Game
from hexentropy.__main__ import parse_args, run_async_game, main as cli_main


async def async_entry() -> None:
    """Async entry point for pygbag / Pyodide WebAssembly execution."""
    config = GameConfig()
    game = Game(config=config, no_audio=False)
    await run_async_game(game)


def entry() -> None:
    if sys.platform in ("emscripten", "wasi"):
        asyncio.run(async_entry())
    else:
        cli_main()


if __name__ == "__main__":
    entry()
