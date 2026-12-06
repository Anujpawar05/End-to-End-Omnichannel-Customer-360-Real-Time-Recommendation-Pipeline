from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_DIR = PROJECT_ROOT / "rees46"
STAGING_DIR = SOURCE_DIR / "local_staging"

CONTRACT_VERSION = "1.0"
BATCH_SIZE = 100_000

BENCHMARK_SCALES = (
    10_000,
    100_000,
    1_000_000,
    10_000_000,
)

WEB_SOURCE = SOURCE_DIR / "2019-Oct.csv"
POS_SOURCE = SOURCE_DIR / "synthetic_pos.csv"
MOBILE_SOURCE = SOURCE_DIR / "synthetic_mobile.jsonl"

SOURCE_MANIFEST = SOURCE_DIR / "source_manifest.json"