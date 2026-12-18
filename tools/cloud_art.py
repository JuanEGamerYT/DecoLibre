"""Adapt only the Linux x86-64 host build of ART Pie to modern mmap semantics."""

import hashlib
import sys
from pathlib import Path

SHA = "b3fb987e5d1dc46e872c43f704a364110a0999c3094a9d0f4c218ddec8135094"
ANCHOR = (
    "  uint8_t* actual = reinterpret_cast<uint8_t*>(MapInternal(page_aligned_expected,"
)
HOST = """#if defined(__linux__) && defined(__x86_64__) && !defined(__ANDROID__)
  // ART checks for an exact address. Do not replace an occupied mapping.
  // Linux 4.17+ supports MAP_FIXED_NOREPLACE, absent in Pie host headers.
  if (page_aligned_expected != nullptr && (flags & MAP_FIXED) == 0) {
    constexpr int kMapFixedNoReplace = 0x100000;
    flags |= kMapFixedNoReplace;
  }
#endif
"""


def patch(data):
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Expected unmodified ART android-9.0.0_r61")
    text = data.decode()
    if text.count(ANCHOR) != 1:
        raise ValueError("Unexpected MapFileAtAddress")
    return text.replace(ANCHOR, HOST + ANCHOR)


if __name__ == "__main__":
    path = Path(sys.argv[1]) / "art/runtime/mem_map.cc"
    path.write_text(patch(path.read_bytes()))
