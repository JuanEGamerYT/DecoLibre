// SPDX-License-Identifier: Apache-2.0
// Private native ABI of the 32-bit Android Pie lab image only.
// Surface::lock uses CPU buffers. No EGL, JIT or direct framebuffer writes.
typedef unsigned int u32;
typedef unsigned char u8;
typedef struct { int w,h,stride,format; u32 *bits; u32 reserved[6]; } Buffer;
#include "logo.h"
extern void binder_self(void **) __asm__("_ZN7android12ProcessState4selfEv");
extern void pool(void *) __asm__("_ZN7android12ProcessState15startThreadPoolEv");
extern void client_init(void *) __asm__("_ZN7android21SurfaceComposerClientC1Ev");
extern void retain(void *,const void *) __asm__("_ZNK7android7RefBase9incStrongEPKv");
extern int check(void *) __asm__("_ZNK7android21SurfaceComposerClient9initCheckEv");
extern void name_init(void *,const char *) __asm__("_ZN7android7String8C1EPKc");
extern int create(void *,void *,u32,u32,int,void **,u32,void *,int,int)
 __asm__("_ZN7android21SurfaceComposerClient20createSurfaceCheckedERKNS_7String8EjjiPNS_2spINS_14SurfaceControlEEEjPS5_ii");
// Non-trivial sp<T> results are returned via a caller-provided slot on ARM32.
extern void get_surface(void **,void *) __asm__("_ZNK7android14SurfaceControl10getSurfaceEv");
extern int lock(void *,Buffer *,void *) __asm__("_ZN7android7Surface4lockEP20ANativeWindow_BufferP5ARect");
extern int post(void *) __asm__("_ZN7android7Surface13unlockAndPostEv");
extern int __system_property_get(const char *,char *);
extern int usleep(unsigned);
extern void _exit(int) __attribute__((noreturn));
extern unsigned alarm(unsigned);
static unsigned long long client[512], name[8];
static int frame(void *surface,int phase) {
    Buffer b={0};
    if(lock(surface,&b,0)) return 1;
    if(!b.bits || b.w!=1280 || b.h!=720 || b.stride<b.w || b.stride>4096 ||
        (b.format!=1 && b.format!=2)) {post(surface);return 1;}
    for(int y=0;y<b.h;y++){
        u32 *r=b.bits+y*b.stride;
        for(int x=0;x<b.w;x++) r[x]=0xff000000;
    }
    for(int y=0;y<HEIGHT;y++){
        u32 *r=b.bits+(y+(720-HEIGHT)/2)*b.stride+320;
        for(int x=0;x<640;x++){
            const u8 *p=rgb+3*(640*y+x);
            r[x]=0xff000000u|p[0]|((u32)p[1]<<8)|((u32)p[2]<<16);
        }
    }
    for(int i=0;i<3;i++)
        for(int y=-4;y<=4;y++) for(int x=-4;x<=4;x++)
            if(x*x+y*y<=16)
                b.bits[(DOT_Y+y)*b.stride+DOT_X+16*i+x]=(i==phase)?0xffc4f85b:0xff666666;
    return post(surface);
}
void run(void) {
    alarm(30);
    void *ps=0,*sc=0,*surface=0;
    binder_self(&ps);
    if(!ps)_exit(1);
    pool(ps);
    client_init(client);
    retain(client,client);
    if(check(client))_exit(2);
    name_init(name,"Candy");
    if(create(client,name,1280,720,1,&sc,0,0,-1,-1) || !sc)_exit(3);
    get_surface(&surface,sc);
    if(!surface)_exit(4);
    for(int i=0, phase=0;i<2400;i++,phase=phase==2?0:phase+1){
        char value[128]={0};
        if(__system_property_get("service.bootanim.exit",value)>0 && value[0]=='1')break;
        alarm(20);
        if(frame(surface,phase))_exit(5);
        usleep(500000);
    }
    // All native references are owned for this short-lived process's lifetime.
    _exit(0);
}
__asm__(".global _start\n.type _start,%function\n_start:\n b run\n");
