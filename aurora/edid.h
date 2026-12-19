#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

// Read only CTA HDR Static Metadata and Colorimetry. Never export EDID identifiers.
enum { PQ = 1, HLG = 2, STATIC1 = 4, BT2020 = 8 };
static int hdr_flags(const uint8_t *data, size_t size) {
    static const uint8_t header[] = {0,255,255,255,255,255,255,0};
    if (!data || size < 128 || memcmp(data, header, sizeof(header)) ||
        size != 128u * (1u + data[126])) return -1;
    int flags = 0;
    for (size_t offset = 0; offset < size; offset += 128) {
        const uint8_t *p = data + offset;
        uint8_t sum = 0;
        for (int i = 0; i < 128; i++) sum += p[i];
        if (sum) return -1;
        if (!offset || p[0] != 2 || p[1] < 3 || !p[2]) continue;
        unsigned end = p[2];
        if (end < 4 || end > 127) return -1;
        for (unsigned i = 4; i < end;) {
            unsigned tag = p[i] >> 5, n = p[i] & 31;
            i++;
            if (i + n > end) return -1;
            if (tag == 7 && n >= 3) {
                if (p[i] == 6) {
                    if (p[i+1] & 4) flags |= PQ;
                    if (p[i+1] & 8) flags |= HLG;
                    if (p[i+2] & 1) flags |= STATIC1;
                }
                if (p[i] == 5 && (p[i+1] & 0xe0)) flags |= BT2020;
            }
            i += n;
        }
    }
    return flags;
}
