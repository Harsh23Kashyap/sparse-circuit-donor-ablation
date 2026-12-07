"""Record sha256 and size of every ae.pt in the released SAE zip without writing it to disk or unpickling it.

The zip is read over HTTP range requests in 16 MB blocks; zipfile checks each member's CRC32 on a full read.
"""
import hashlib
import io
import json
import sys
import urllib.request
import zipfile

REPO = "saprmarks/pythia-70m-deduped-saes"
REV = "50a434461d36ed78d1b0b901944e6edc829f1dce"
NAME = "dictionaries_pythia-70m-deduped_10.zip"
URL = f"https://huggingface.co/{REPO}/resolve/{REV}/{NAME}"
BLOCK = 16 * 1024 * 1024


class RangeFile(io.RawIOBase):
    def __init__(self, url):
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req) as r:
            self.url = r.geturl()
            self.size = int(r.headers["Content-Length"])
        self.pos = 0
        self.cache = {}

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def _block(self, k):
        if k not in self.cache:
            if len(self.cache) > 4:
                self.cache.pop(next(iter(self.cache)))
            lo, hi = k * BLOCK, min(self.size, (k + 1) * BLOCK) - 1
            req = urllib.request.Request(self.url, headers={"Range": f"bytes={lo}-{hi}"})
            with urllib.request.urlopen(req) as r:
                self.cache[k] = r.read()
        return self.cache[k]

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        out = bytearray()
        while n > 0 and self.pos < self.size:
            k, o = divmod(self.pos, BLOCK)
            chunk = self._block(k)[o:o + n]
            out += chunk
            self.pos += len(chunk)
            n -= len(chunk)
        return bytes(out)


def main(out_path):
    zf = zipfile.ZipFile(RangeFile(URL))
    rows = []
    for info in zf.infolist():
        if not info.filename.endswith("ae.pt"):
            continue
        h = hashlib.sha256()
        with zf.open(info) as f:
            while True:
                b = f.read(1 << 20)
                if not b:
                    break
                h.update(b)
        rows.append({"member": info.filename, "bytes": info.file_size, "sha256": h.hexdigest()})
        print(info.filename, info.file_size, h.hexdigest(), flush=True)
    with open(out_path, "x") as f:
        json.dump({"source": URL, "repo": REPO, "revision": REV, "zip": NAME, "pickles": rows}, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
