// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <sys/ioctl.h>
#include <unistd.h>

// Rockchip 4.4 Utgard ABI. Only request the reported kernel interface version.
struct DlMaliVersion {
    uint64_t context;
    uint32_t version;
    int32_t compatible;
};
#define DL_MALI_VERSION _IOWR(0x82, 3, struct DlMaliVersion)
#define DL_MALI_API 900u

static inline void dlMaliDiagnostics(void) {
    int saved = errno;
    int fd = open("/dev/mali", O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        DL_GPU_LOG("mali open errno=%d", errno);
    } else {
        struct DlMaliVersion v = {0, (DL_MALI_API << 16) | DL_MALI_API, 0};
        if (ioctl(fd, DL_MALI_VERSION, &v))
            DL_GPU_LOG("mali version errno=%d", errno);
        else if ((v.version >> 16) != (v.version & 65535u))
            DL_GPU_LOG("mali invalid version=%u", v.version);
        else
            DL_GPU_LOG("mali kernel API=%u matches reference 900=%d", v.version >> 16, v.compatible);
        close(fd);
    }
    fd = open("/dev/ion", O_RDONLY | O_CLOEXEC);
    int ionError = fd < 0 ? errno : 0;
    DL_GPU_LOG("ion open errno=%d", ionError);
    if (fd >= 0) close(fd);
    fd = open("/dev/graphics/fb0", O_RDONLY | O_CLOEXEC);
    if (fd < 0 && errno == ENOENT) fd = open("/dev/fb0", O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        DL_GPU_LOG("fb open errno=%d", errno);
    } else {
        struct fb_var_screeninfo v;
        struct fb_fix_screeninfo f;
        if (ioctl(fd, FBIOGET_VSCREENINFO, &v) || ioctl(fd, FBIOGET_FSCREENINFO, &f))
            DL_GPU_LOG("fb query errno=%d", errno);
        else
            DL_GPU_LOG("fb %ux%u virtual=%ux%u bpp=%u strideBytes=%u bytes=%u",
                       v.xres, v.yres, v.xres_virtual, v.yres_virtual,
                       v.bits_per_pixel, f.line_length, f.smem_len);
        close(fd);
    }
    errno = saved;
}
