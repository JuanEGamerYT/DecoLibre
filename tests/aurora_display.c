// Mock the KMS boundary only. Exercise the real timing, socket and mode selection.
#define DL_TEST
#include "../aurora/display.c"
#include <assert.h>
static uint8_t edid[256];
static uint32_t ids[] = {1,2,3};
static uint64_t vals[] = {23,15,19};
static drmModeObjectProperties props = {.count_props=3, .props=ids, .prop_values=vals};
drmModeObjectPropertiesPtr drmModeObjectGetProperties(int fd, uint32_t obj, uint32_t type) {
    return &props;
}
void drmModeFreeObjectProperties(drmModeObjectPropertiesPtr p) {}
drmModePropertyPtr drmModeGetProperty(int fd, uint32_t id) {
    static drmModePropertyRes p;
    const char *names[] = {"", "EDID", "hdmi_output_mode_capacity", "hdmi_color_depth_capacity"};
    p.prop_id=id;
    strcpy(p.name, names[id]);
    return &p;
}
void drmModeFreeProperty(drmModePropertyPtr p) {}
drmModePropertyBlobPtr drmModeGetPropertyBlob(int fd, uint32_t id) {
    static drmModePropertyBlobRes blob = {.length=256, .data=edid};
    assert(id == 23);
    return &blob;
}
void drmModeFreePropertyBlob(drmModePropertyBlobPtr p) {}
static void checksum(uint8_t *p) {
    p[127]=0;
    for(int i=0;i<127;i++) p[127]-=p[i];
}
static void check_hdr(void) {
    memset(edid+1,255,6);
    checksum(edid);
    assert(hdr_flags(edid,128)==0);
    edid[126]=1;
    checksum(edid);
    assert(hdr_flags(edid,128)==-1);
    uint8_t *cta=edid+128;
    uint8_t blocks[]={2,3,12,0,0xe3,6,12,1,0xe3,5,0xc0,0};
    memcpy(cta,blocks,sizeof(blocks));
    checksum(cta);
    assert(hdr_flags(edid,256)==(PQ|HLG|STATIC1|BT2020));
    cta[6]=4;
    assert(hdr_flags(edid,256)==-1);
    checksum(cta);
    assert(hdr_flags(edid,256)==(PQ|STATIC1|BT2020));
    cta[2]=11;
    checksum(cta);
    assert(hdr_flags(edid,256)==-1);
    cta[2]=12;
    checksum(cta);
}
static drmModeModeInfo pending;
static drmModeCrtc actual;
static int changes, fail_apply;
static char request;
int drmModeCreatePropertyBlob(int fd, const void *data, size_t n, uint32_t *id) {
    assert(n == sizeof(pending));
    memcpy(&pending, data, n);
    *id = 1;
    return 0;
}
int drmModeDestroyPropertyBlob(int fd, uint32_t id) { return 0; }
drmModeAtomicReqPtr drmModeAtomicAlloc(void) { return (void *)&request; }
void drmModeAtomicFree(drmModeAtomicReqPtr req) {}
int drmModeAtomicAddProperty(drmModeAtomicReqPtr r, uint32_t id, uint32_t p, uint64_t v) { return 1; }
int drmModeAtomicCommit(int fd, drmModeAtomicReqPtr r, uint32_t flags, void *u) {
    if (pending.hdisplay == 720) return -1;
    if (flags & DRM_MODE_ATOMIC_TEST_ONLY) return 0;
    if (fail_apply) return -1;
    actual.mode = pending;
    actual.mode_valid = 1;
    changes++;
    return 0;
}
drmModeCrtcPtr drmModeGetCrtc(int fd, uint32_t id) { return &actual; }
void drmModeFreeCrtc(drmModeCrtcPtr cr) {}

int main(int argc, char **argv) {
    check_hdr();
    signal(SIGPIPE, SIG_IGN);
    drmModeModeInfo modes[] = {
        {.hdisplay=1280,.vdisplay=720,.clock=74250,.htotal=1650,.vtotal=750},
        {.hdisplay=1920,.vdisplay=1080,.clock=148500,.htotal=2200,.vtotal=1125},
        {.hdisplay=3840,.vdisplay=2160,.clock=594000,.htotal=4400,.vtotal=2250,.type=DRM_MODE_TYPE_PREFERRED},
        {.hdisplay=720,.vdisplay=480,.clock=27000,.htotal=858,.vtotal=525}
    };
    drmModeConnector c = {.count_modes=4,.modes=modes};
    struct screen s = {.old=modes[0],.w=1280,.h=720};
    int sv[2];
    assert(!socketpair(AF_UNIX, SOCK_STREAM, 0, sv));
    assert(refresh(modes) == 60000);
    assert(!eligible(&modes[2],1) && eligible(&modes[2],0));
    transact(sv[0], &s, &c, "LIST");
    char buf[1024] = {0};
    assert(read(sv[1], buf, sizeof(buf)-1)>0);
    assert(strstr(buf, "CAPS 15 19 13\n"));
    assert(strstr(buf, "AUTO 1920 1080 60000") && !strstr(buf,"MODE 720 480"));
    transact(sv[0], &s, &c, "FAKE");
    assert(changes == 0);
    fail_apply=1;
    transact(sv[0], &s, &c, "AUTO");
    assert(changes == 0);
    fail_apply=0;
    assert(write(sv[1],"N",1)==1);
    transact(sv[0], &s, &c, "AUTO");
    assert(changes == 2 && actual.mode.hdisplay == 1280);
    assert(write(sv[1],"Y",1)==1);
    transact(sv[0], &s, &c, "1920 1080 60000");
    assert(changes == 3 && actual.mode.hdisplay == 1920);
    actual.mode=s.old;
    if (argc > 1) {
        int64_t start = elapsed_ms();
        transact(sv[0], &s, &c, "AUTO");
        int64_t duration = elapsed_ms() - start;
        assert(duration >= 15000 && duration < 16500 && actual.mode.hdisplay == 1280);
        printf("Timeout %lld ms, restored 720p\n",(long long)duration);
    }
    close(sv[1]);
    transact(sv[0], &s, &c, "AUTO");
    assert(actual.mode.hdisplay == 1280);
    close(sv[0]);
    puts("KMS mock OK");
}
