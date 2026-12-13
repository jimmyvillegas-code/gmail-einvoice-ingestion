"""Clock using the system time in UTC."""

import datetime


class SystemClock:
    def now_epoch(self) -> int:
        return int(datetime.datetime.now(datetime.timezone.utc).timestamp())

    def now_iso(self) -> str:
        return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
