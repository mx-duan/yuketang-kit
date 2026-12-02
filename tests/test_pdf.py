"""PDF 合成的基础测试：JPEG 头解析、直嵌写盘、页数读回。

不依赖真实图片：手工拼一个只有 SOI/SOF/EOI 的最小 JPEG 头，
上游的 jpeg_size 只需要 SOF 段就能拿到宽高。

临时文件放在仓库内的 .state/test-tmp：部分受限环境下系统临时目录不可写，
用 tempfile 的默认目录会误报 PermissionError。
"""

from __future__ import annotations

import shutil
import struct
import sys
import uuid
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ytk  # noqa: E402,F401 - 触发 vendor 路径注入
from yuketang_courseware import pdf  # noqa: E402

TMP_ROOT = ROOT / ".state" / "test-tmp"


def fake_jpeg(width: int = 1280, height: int = 720, components: int = 3) -> bytes:
    sof = b"\xff\xc0" + struct.pack(">H", 17) + b"\x08" + struct.pack(">HH", height, width) + bytes([components])
    return b"\xff\xd8" + sof + b"\x00" * 8 + b"\xff\xd9"


class TempMixin:
    def setUp(self) -> None:
        TMP_ROOT.mkdir(parents=True, exist_ok=True)
        self.workdir = TMP_ROOT / uuid.uuid4().hex
        self.workdir.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.workdir, ignore_errors=True)


class JpegHeaderTest(unittest.TestCase):
    def test_reads_dimensions(self):
        self.assertEqual(pdf.jpeg_size(fake_jpeg(1280, 720)), (1280, 720, 3))

    def test_rejects_non_jpeg(self):
        with self.assertRaises(pdf.PdfError):
            pdf.jpeg_size(b"not a jpeg")

    def test_detects_truncated_image(self):
        truncated = fake_jpeg()[:-2]  # 去掉 EOI
        self.assertFalse(pdf.has_eoi(truncated))
        with self.assertRaises(pdf.PdfError):
            pdf.page_from_bytes(truncated)


class WritePdfTest(TempMixin, unittest.TestCase):
    def test_roundtrip_page_count(self):
        pages = [pdf.page_from_bytes(fake_jpeg(1280, 720)) for _ in range(3)]
        dest = self.workdir / "out.pdf"
        self.assertEqual(pdf.write_pdf(pages, dest), 3)
        self.assertTrue(pdf.looks_complete(dest))
        self.assertEqual(pdf.count_pages(dest), 3)

    def test_mixed_page_sizes_kept(self):
        pages = [
            pdf.page_from_bytes(fake_jpeg(1280, 720)),
            pdf.page_from_bytes(fake_jpeg(1024, 768)),
        ]
        dest = self.workdir / "mixed.pdf"
        pdf.write_pdf(pages, dest)
        self.assertEqual(pdf.count_pages(dest), 2)


if __name__ == "__main__":
    unittest.main()
