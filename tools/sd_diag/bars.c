// SPDX-License-Identifier: Apache-2.0
// Display-only framebuffer test. No device other than fb0 is opened.
#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

static unsigned channel(unsigned value, struct fb_bitfield field) {
    if (!field.length || field.length > 8 || field.offset > 31) return 0;
    return (value >> (8 - field.length)) << field.offset;
}

int main(int argc, char **argv) {
    int fd = open("/dev/fb0", O_RDWR);
    struct fb_fix_screeninfo fix;
    struct fb_var_screeninfo var;
    if (fd < 0 || ioctl(fd, FBIOGET_FSCREENINFO, &fix) ||
        ioctl(fd, FBIOGET_VSCREENINFO, &var)) return 1;
    printf("fb0=%ux%u bpp=%u stride=%u\n", var.xres, var.yres,
           var.bits_per_pixel, fix.line_length);
    unsigned bytes = var.bits_per_pixel / 8;
    if ((bytes != 2 && bytes != 4) || !var.xres || !var.yres ||
        var.xres > 4096 || var.yres > 4096 ||
        ((uint64_t)var.xres + var.xoffset) * bytes > fix.line_length ||
        ((uint64_t)var.yres + var.yoffset) * fix.line_length > fix.smem_len)
        return 2;
    uint8_t *base = mmap(NULL, fix.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (base == MAP_FAILED) return 3;
    unsigned mode = argc == 2 ? argv[1][0] : 'A';
    unsigned footer = mode == 'B' ? 1 : mode == 'C' ? 6 : 2;
    for (unsigned y = 0; y < var.yres; ++y) {
        uint8_t *line = base + (y + var.yoffset) * fix.line_length + var.xoffset * bytes;
        for (unsigned x = 0; x < var.xres; ++x) {
            unsigned col = y < var.yres * 3 / 4 ? 7 - x * 8 / var.xres : footer;
            uint32_t pixel = channel(col & 4 ? 255 : 0, var.red) |
                             channel(col & 2 ? 255 : 0, var.green) |
                             channel(col & 1 ? 255 : 0, var.blue) |
                             channel(255, var.transp);
            memcpy(line + x * bytes, &pixel, bytes);
        }
    }
    munmap(base, fix.smem_len);
    close(fd);
    return 0;
}
