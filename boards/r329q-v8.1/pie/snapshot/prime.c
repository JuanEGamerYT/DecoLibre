// SPDX-License-Identifier: Apache-2.0
// Only the two libdrm entry points imported by the 32-bit Utgard EGL build.
// Not a general replacement for Android libdrm.
#include <linux/types.h>
#include <asm/ioctl.h>
#include <asm/errno.h>
extern int ioctl(int, unsigned long, ...);
extern int *__errno(void);
struct prime_import { __u32 handle, flags; __s32 fd; };
_Static_assert(sizeof(struct prime_import)==12,"unexpected ARM UAPI");
int drmIoctl(int fd, unsigned long request, void *arg) {
    int rc;
    do {
        rc=ioctl(fd, request, arg);
    } while(rc<0 && (*__errno()==EINTR || *__errno()==EAGAIN));
    return rc;
}
int drmPrimeFDToHandle(int drm, int dma, __u32 *handle) {
    if (!handle) { *__errno()=EINVAL; return -1; }
    struct prime_import args={0,0,dma};
    int rc=drmIoctl(drm,_IOWR('d',0x2e,struct prime_import),&args);
    if(!rc)*handle=args.handle;
    return rc;
}
