import re
from pathlib import Path
from tempfile import TemporaryFile


class LocalStorage:
    kind = "local"

    def __init__(self, root: Path):
        self.root = root

    def path(self, key: str) -> Path:
        if not re.fullmatch(r"(?:image|document|avatar)/[0-9]{6}/[a-f0-9]{32}\.[a-z]{3,4}", key):
            raise ValueError("非法存储键")
        root = self.root.resolve()
        path = root / key
        if path.resolve() != path:
            raise ValueError("存储路径包含符号链接")
        return path

    def put(self, key: str, data: bytes) -> None:
        path = self.path(key)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as stream:
            try:
                stream.write(data)
                stream.flush()
            except OSError:
                path.unlink(missing_ok=True)
                raise

    def read(self, key: str) -> bytes:
        return self.path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self.path(key).is_file()

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)

    def health_check(self) -> bool:
        try:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            with TemporaryFile(dir=self.root):
                return True
        except OSError:
            return False
