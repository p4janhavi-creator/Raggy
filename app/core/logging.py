import logging


def setup_logging(env: str) -> None:
    logging.basicConfig(
        level=logging.DEBUG if env == "dev" else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
