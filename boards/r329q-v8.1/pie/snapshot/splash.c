// SPDX-License-Identifier: Apache-2.0
// One frame in the SD initramfs. Always hand PID 1 to the original Android init.
#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#include "logo.h"

static void show(int fd) {
    struct fb_fix_screeninfo f;
    struct fb_var_screeninfo v;
    if (ioctl(fd,FBIOGET_FSCREENINFO,&f) || ioctl(fd,FBIOGET_VSCREENINFO,&v)) return;
    if (v.bits_per_pixel!=32 || v.xres<640 || v.yres<220 ||
        v.red.length!=8 || v.green.length!=8 || v.blue.length!=8 ||
        v.red.offset>24 || v.green.offset>24 || v.blue.offset>24 ||
        ((uint64_t)v.xres+v.xoffset)*4>f.line_length ||
        ((uint64_t)v.yres+v.yoffset)*f.line_length>f.smem_len ||
        f.smem_len>128*1024*1024 || f.line_length%4) return;
    unsigned char *base=mmap(NULL,f.smem_len,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if (base==MAP_FAILED) return;
    ioctl(fd,FBIOBLANK,FB_BLANK_UNBLANK);
    uint32_t a=v.transp.length==8 && v.transp.offset<=24 ? 255u<<v.transp.offset : 0;
    for(unsigned y=0;y<220;y++){
        uint32_t *row=(uint32_t*)(base+(v.yoffset+(v.yres-220)/2+y)*f.line_length);
        for(unsigned x=0;x<640;x++){
            const unsigned char *p=rgb+(y*640+x)*3;
            row[v.xoffset+(v.xres-640)/2+x]=a|((uint32_t)p[0]<<v.red.offset)|
                ((uint32_t)p[1]<<v.green.offset)|((uint32_t)p[2]<<v.blue.offset);
        }
    }
    munmap(base,f.smem_len);
}

int main(void) {
    if(getpid()!=1) return 1;
    if(!mknod("/dl-fb",S_IFCHR|0600,makedev(29,0))){
        int fd=open("/dl-fb",O_RDWR|O_CLOEXEC);
        unlink("/dl-fb");
        if(fd>=0){show(fd);close(fd);}
    }
    execl("/init","/init",(char*)0);
    return 127;
}
