import errno
import os

import pytest

from gate.files import FileStore


@pytest.mark.parametrize("fail", [False, True])
def test_directory_sync_closes_descriptor(tmp_path, monkeypatch, fail):
    descriptors = []
    fsync = os.fsync
    failure = OSError(errno.EIO, "directory sync failed")

    def sync(fd):
        assert os.path.samestat(os.fstat(fd), tmp_path.stat())
        descriptors.append(fd)
        if fail:
            raise failure
        fsync(fd)

    monkeypatch.setattr(os, "fsync", sync)
    if fail:
        with pytest.raises(OSError) as raised:
            FileStore.fsync_dir(tmp_path)
        assert raised.value is failure
    else:
        FileStore.fsync_dir(tmp_path)

    fd, = descriptors
    with pytest.raises(OSError) as closed:
        os.fstat(fd)
    assert closed.value.errno == errno.EBADF
