from datetime import datetime, timedelta, timezone

CHINA_TIME = timezone(timedelta(hours=8))


def china_now() -> datetime:
    """按中国标准时间生成 MySQL DATETIME 使用的无时区时间。"""
    return datetime.now(CHINA_TIME).replace(tzinfo=None)
