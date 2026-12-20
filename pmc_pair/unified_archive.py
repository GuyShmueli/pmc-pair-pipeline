"""Deterministic packaging of final, already authorized bytes. No content transformation."""
from hashlib import sha256
from stat import S_IFREG
from zipfile import ZipInfo, ZIP_STORED


def write_component(archive, member, data, size, digest):
    if len(data) != size or sha256(data).hexdigest() != digest:
        raise ValueError(f"Component differs from approved manifest: {member}")
    info = ZipInfo(member, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (S_IFREG | 0o644) << 16
    info.compress_type = ZIP_STORED
    archive.writestr(info, data)
