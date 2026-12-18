/* Exercise the real output path with fake TinyALSA devices. */
#include <assert.h>
#include <stdint.h>
#include <unistd.h>
#include <string.h>
#include <errno.h>
struct pcm { int ready; };
struct mixer { const char *name; };
struct pcm_config { int channels, rate, format, period_size, period_count; };
enum {PCM_FORMAT_S16_LE,PCM_OUT};
struct audio_stream { int unused; };
struct audio_stream_out { struct audio_stream common; };
struct stub_stream_out { struct audio_stream_out stream; struct pcm *hdmi; };
static struct pcm device = {1};
static struct mixer cards[] = {{"internal"},{"rockchip,hdmi"}};
static int opens, closes, failure;
static struct mixer *mixer_open(unsigned i) { return i<2 ? &cards[i] : NULL; }
static const char *mixer_get_name(struct mixer *m) { return m->name; }
static void mixer_close(struct mixer *m) {}
static struct pcm *pcm_open(unsigned i, unsigned sub, int flags, struct pcm_config *c) {
    assert(i==1 && sub==0 && flags==PCM_OUT);
    assert(c->channels==2 && c->rate==48000 && c->format==PCM_FORMAT_S16_LE);
    ++opens;
    return &device;
}
static int pcm_is_ready(struct pcm *p) { return p->ready; }
static void pcm_close(struct pcm *p) { ++closes; }
static int pcm_write(struct pcm *p, const void *buf, unsigned size) { return failure; }
static int out_standby(struct audio_stream *stream) {
    struct stub_stream_out *out=(void *)stream;
    if(out->hdmi) pcm_close(out->hdmi);
    out->hdmi=NULL;
    return 0;
}
#include "../boards/r329q-v8.1/pie/lab/hdmi.c.in"
int main(void) {
    struct stub_stream_out out={0};
    uint32_t frame=0;
    assert(out_write(&out.stream,&frame,3)==-EINVAL && !opens);
    assert(out_write(&out.stream,&frame,4)==4 && opens==1);
    failure=1;
    assert(out_write(&out.stream,&frame,4)==-EIO && closes==1 && !out.hdmi);
    device.ready=0;
    assert(out_write(&out.stream,&frame,4)==-EIO && closes==2);
    cards[1].name="analog";
    assert(out_write(&out.stream,&frame,4)==-EIO && opens==2);
    return 0;
}
