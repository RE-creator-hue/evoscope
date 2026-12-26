"""从固定的 PyPI 源码归档恢复研究样本，不安装、不导入目标项目。"""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import urlopen

BASE = Path(__file__).resolve().parents[1]
MAX_BYTES = 12 * 1024 * 1024  # 为本实验的小型压缩包和包内代码分别设置上限
DEVICE = re.compile(r"^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)", re.I)


def download(url):
    with urlopen(url, timeout=45) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"下载超出大小限制：{url}")
    return data


def check_index(source):
    """可选核验：PyPI 给出的 sdist 地址、摘要和 UTC 上传日期是否与清单相符。"""
    api = f"https://pypi.org/pypi/{source['project'].lower()}/{source['version']}/json"
    for file in json.loads(download(api))["urls"]:
        if (file["packagetype"] == "sdist" and file["url"] == source["url"]
                and file["digests"]["sha256"] == source["sha256"]
                and file["upload_time_iso_8601"][:10] == source["date"]):
            return
    raise ValueError(f"PyPI 索引与清单不一致：{api}")


def archive_bytes(source, cache, offline):
    """命中缓存时也必须校验；新下载的字节通过校验后才写入。"""
    url = urlsplit(source["url"])
    name = url.path.rsplit("/", 1)[-1]
    if (url.scheme != "https" or url.netloc != "files.pythonhosted.org"
            or not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.tar\.gz", name)):
        raise ValueError("需要 PyPI 的 HTTPS tar.gz 源码包地址")
    archive = cache / "archives" / name
    if archive.resolve() != archive:
        raise ValueError(f"缓存路径包含链接：{archive}")
    cached = archive.is_file()
    if offline and not cached:
        raise FileNotFoundError(f"离线模式缺少归档：{archive}")
    data = archive.read_bytes() if cached else download(source["url"])
    if hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise ValueError(f"SHA-256 校验失败，请核对清单和归档：{archive}")
    if not cached:
        archive.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=archive.parent) as tmp:
            staged = Path(tmp) / name
            staged.write_bytes(data)
            staged.replace(archive)
    return data


def package_files(data, prefix):
    """仅收集包目录内合法的普通 Python 文件，不让 tar 直接写入磁盘。"""
    files, seen = {}, set()
    total = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar:
            if not member.name.startswith(prefix + "/") or not member.name.endswith(".py"):
                continue
            name = member.name[len(prefix) + 1:]
            if (not member.isfile() or name.casefold() in seen
                    or not re.fullmatch(r"(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+\.py", name)
                    or any(DEVICE.match(p) for p in name.split("/"))):
                raise ValueError(f"包内路径不合法或重复：{name}")
            total += member.size
            if total > MAX_BYTES:
                raise ValueError("包内源码超出大小限制")
            seen.add(name.casefold())
            with tar.extractfile(member) as stream:
                files[name] = stream.read()
    if "__init__.py" not in files:
        raise ValueError(f"未找到目标包的 __init__.py：{prefix}")
    return files


def restore(source, base=BASE, offline=False):
    """首次在临时目录写完再改名。后续逐字节核验，避免混入本地新文件。"""
    project, version = source["project"], source["version"]
    if (not re.fullmatch("[A-Za-z]+", project) or DEVICE.match(project)
            or not re.fullmatch(r"\d+\.\d+\.\d+", version)):
        raise ValueError("项目名或版本号不符合实验清单格式")
    root = base / ".cache" / project / version / project.lower()
    if source["root"] != root.relative_to(base).as_posix() or root.resolve() != root:
        raise ValueError(f"不符合预期的样本路径：{source['root']}")
    data = archive_bytes(source, base / ".cache", offline)
    files = package_files(data, source["prefix"])
    if root.exists():
        actual = {p.relative_to(root).as_posix() for p in root.rglob("*.py")}
        if actual != files.keys() or any(
                (root / path).resolve() != root / path or (root / path).read_bytes() != code
                for path, code in files.items()):
            raise ValueError(f"缓存样本与归档不符，请移走此目录后重试：{root}")
    else:
        root.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=root.parent) as tmp:
            staged = Path(tmp) / root.name
            for path, code in files.items():
                target = staged / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(code)
            staged.rename(root)
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--offline", action="store_true", help="仅使用已缓存的源码归档")
    modes.add_argument("--check-index", action="store_true", help="额外联网核对 PyPI 发布元数据")
    args = parser.parse_args()
    for source in json.loads((BASE / "sources.json").read_bytes())["sources"]:
        if args.check_index:
            check_index(source)
        count = restore(source, offline=args.offline)
        print(f"{source['project']} {source['version']}  SHA-256 OK  {count} files")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, tarfile.TarError) as error:
        raise SystemExit(f"样本准备失败：{error}")
