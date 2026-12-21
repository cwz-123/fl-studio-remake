"""Fetch only the Basic Pitch ONNX weights from the verified PyPI wheel."""
import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

MODEL = Path(__file__).with_name("nmp.onnx")
SHA = "2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec"


def verify(data, digest=SHA):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Unexpected SHA256")
    return data


if __name__ == "__main__":
    if MODEL.exists():
        verify(MODEL.read_bytes())
    else:
        url = "https://files.pythonhosted.org/packages/99/0e/3a36d22562daeb0ae3c78ac78da3f8dba96543c5576ed57d4acb8ddbab5b/basic_pitch-0.4.0-py2.py3-none-any.whl"
        with urllib.request.urlopen(url, timeout=60) as response:
            wheel = verify(response.read(), "738adb503aae7fdfc7d1e1511aa0ce35052315f260a19531ef4c356708425db0")
        with zipfile.ZipFile(io.BytesIO(wheel)) as archive:
            data = verify(archive.read("basic_pitch/saved_models/icassp_2022/nmp.onnx"))
        with MODEL.open("xb") as f:
            f.write(data)
    print("Verified", MODEL)
