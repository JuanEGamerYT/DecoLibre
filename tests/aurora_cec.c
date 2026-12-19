#include "../aurora/cec.c"
#include <assert.h>
#include <stdio.h>

static int events;
static void event(const hdmi_event_t *e, void *arg) {
    assert(e->type == HDMI_EVENT_CEC_MESSAGE && e->cec.initiator == CEC_ADDR_TV);
    assert(e->cec.destination == CEC_ADDR_PLAYBACK_1);
    if (!events) {
        assert(e->cec.length == 2 && e->cec.body[0] == 0x44 && e->cec.body[1] == 1);
    } else assert(e->cec.length == 1 && e->cec.body[0] == 0x45);
    events++;
}
int main(void) {
    struct adapter a = {.lock=PTHREAD_MUTEX_INITIALIZER, .fd=-1, .enabled=1, .control=1};
    callback(&a.api, event, NULL);
    struct cec_msg msg = {.len=3,.rx_status=CEC_RX_STATUS_OK,.msg={0x04,0x44,0x01}};
    receive(&a,&msg);
    msg.len=2;
    msg.msg[1]=0x45;
    receive(&a,&msg);
    msg.len=17;
    receive(&a,&msg);
    msg.len=1;
    receive(&a,&msg);
    msg.len=2;
    option(&a.api,HDMI_OPTION_SYSTEM_CEC_CONTROL,0);
    receive(&a,&msg);
    assert(events == 2);
    cec_message_t too_long = {.length=16};
    assert(transmit(&a.api,&too_long)==HDMI_RESULT_FAIL);
    assert(playback(4) && playback(8) && playback(11) && !playback(0));
    puts("CEC mock OK");
}
