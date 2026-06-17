"""Entrypoint:  python -m ef_ws_notifier"""

from __future__ import annotations

import logging

from ef_ws_notifier.config import WsConfig


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    config = WsConfig.from_env()
    import uvicorn

    from ef_ws_notifier.app import create_app

    uvicorn.run(create_app(config), host=config.host, port=config.port)


if __name__ == "__main__":
    main()
