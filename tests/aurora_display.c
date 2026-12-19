// Mock the KMS boundary only. Exercise the real timing, socket and mode selection.
#define DL_TEST
#include "../aurora/display.c"
#include <assert.h>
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
