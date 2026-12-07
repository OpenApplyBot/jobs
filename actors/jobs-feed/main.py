import asyncio
import os
from datetime import datetime, timezone
from itertools import islice

from apify import Actor

from feed import filters, read_json, select_jobs, timestamp


async def main():
    async with Actor:
        criteria = filters(await Actor.get_input() or {})
        source_setting = os.getenv("OPENAPPLY_SOURCE_SLUGS")
        sources = None if source_setting is None else {s.strip() for s in source_setting.split(",") if s.strip()}
        store = await Actor.open_key_value_store()
        run = await store.get_value("FEED_STATE")
        if run is None:
            index = await asyncio.to_thread(read_json, "/data/index.json")
            run = {"files": index["files"], "generated_at": index["generated_at"],
                   "started_at": datetime.now(timezone.utc).isoformat()}
            await store.set_value("FEED_STATE", run)
        Actor.log.info("Reading OpenApplyBot snapshot %s", run["generated_at"])
        dataset = await Actor.open_dataset()
        # A resurrected run can already contain paid rows.
        seen = {item["id"] async for item in dataset.iterate_items()}
        now = timestamp(run["started_at"])
        for path in run["files"]:
            remaining = criteria["maxResults"] - len(seen)
            if remaining <= 0:
                break
            rows = await asyncio.to_thread(read_json, path)
            batch = list(islice(select_jobs(rows, criteria, seen, now, sources), remaining))
            if batch:
                result = await Actor.push_data(batch)
                if result.event_charge_limit_reached:
                    break


if __name__ == "__main__":
    asyncio.run(main())
