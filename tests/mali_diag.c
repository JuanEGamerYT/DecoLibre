#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
static int calls, closes, failed;
static char lines[3][192];
#define DL_GPU_LOG(fmt, ...) snprintf(lines[calls++], 192, fmt, __VA_ARGS__)
#define open(path, flags) (failed ? (errno=EACCES, -1) : 42)
#define close(fd) (++closes)
static int query(int fd, unsigned long req, void *data);
#define ioctl query
#include "../media-lab/mali_diag.h"
static int query(int fd, unsigned long req, void *data) {
    assert(fd==42);
    if (req==DL_MALI_VERSION) {
        struct DlMaliVersion *v=data;
        assert(v->version==0x03840384);
        v->compatible=1;
    } else if (req==FBIOGET_VSCREENINFO) {
        *(struct fb_var_screeninfo*)data=(struct fb_var_screeninfo){.xres=1280,.yres=720,.bits_per_pixel=32};
    } else {
        assert(req==FBIOGET_FSCREENINFO);
        *(struct fb_fix_screeninfo*)data=(struct fb_fix_screeninfo){.line_length=5120};
    }
    return 0;
}
int main(void) {
    errno=EBUSY;
    dlMaliDiagnostics();
    assert(errno==EBUSY && calls==3 && closes==3);
    assert(strstr(lines[0],"API=900") && strstr(lines[1],"errno=0") && strstr(lines[2],"1280x720"));
    calls=0;
    failed=1;
    dlMaliDiagnostics();
    assert(errno==EBUSY && calls==3 && closes==3);
    for(int i=0;i<3;i++) assert(strstr(lines[i],"errno=13"));
    return 0;
}
