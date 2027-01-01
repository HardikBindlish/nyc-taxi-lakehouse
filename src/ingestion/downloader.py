import logging
import time
from pathlib import Path

import requests

from .config import ZONE_LOOKUP_URL, IngestionConfig

logger = logging.getLogger(__name__)


def download_file(url: str, dest: Path, cfg: IngestionConfig) -> Path:
    if dest.exists():
        logger.info("event=skip path=%s", dest)
        # print(f"skip {dest}")
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")

    for attempt in range(1, cfg.max_retries + 1):
        try:
            with requests.get(url, stream=True, timeout=cfg.timeout_seconds) as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)
            tmp.replace(dest)
            logger.info("event=saved path=%s", dest)
            # print(f"saved {dest}")
            return dest

        # except requests.RequestException as exc:
        #     print(f"attempt {attempt}/{cfg.max_retries} failed: {exc}")
        #     if attempt == cfg.max_retries:
        #         raise
        #     time.sleep(cfg.backoff_seconds * 2 ** (attempt - 1))

        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else None
            retryable = status is None or status == 429 or status >= 500
            logger.warning(
                "event=retry attempt=%d max=%d status=%s url=%s error=%s",
                attempt,
                cfg.max_retries,
                status,
                url,
                exc,
            )
            # print(f"attempt {attempt}/{cfg.max_retries} failed: {exc}")
            if not retryable or attempt == cfg.max_retries:
                raise
            time.sleep(cfg.backoff_seconds * 2 ** (attempt - 1))

    return dest


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    cfg = IngestionConfig()
    saved = download_file(ZONE_LOOKUP_URL, cfg.zone_lookup_dest(), cfg)
    for year_month in cfg.months:
        download_file(cfg.trip_url(year_month), cfg.trip_dest(year_month), cfg)
