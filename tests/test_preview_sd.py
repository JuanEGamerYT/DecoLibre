from pathlib import Path
import tempfile
import unittest

from aurora.sd import preparar


class PreviewTest(unittest.TestCase):
    def test_wrong_archive_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            archive = folder / "multitool.xz"
            archive.write_bytes(b"not a valid image")
            with self.assertRaises(ValueError):
                preparar.assemble(folder / "Aurora.dl", archive, folder)
            self.assertEqual(list(folder.iterdir()), [archive])

    def test_existing_image_untouched(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            image = folder / preparar.OUT
            image.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                preparar.assemble(None, None, folder)
            self.assertEqual(image.read_bytes(), b"original")
