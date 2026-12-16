"""Index sample regulations into ZVector for semantic search."""

import json
import asyncio
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_regulations(path: Path) -> list:
    with open(path) as f:
        return json.load(f)


async def main():
    data_dir = Path(__file__).parent.parent / "examples" / "data"
    regulations = load_regulations(data_dir / "fca_sample_regulations.json")
    logger.info(f"Loaded {len(regulations)} regulations")

    from regulog_search.zvector_engine import ZVectorRuleIndex

    index = ZVectorRuleIndex(path="./regulog_regulation_index")
    await index.index_regulations(regulations)
    logger.info("Indexing complete")


if __name__ == "__main__":
    asyncio.run(main())
