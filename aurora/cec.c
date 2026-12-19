// Linux CEC framework <-> Android Pie legacy HAL (one playback device).
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <hardware/hdmi_cec.h>
#include <linux/cec.h>

struct adapter {
    hdmi_cec_device_t api;
    int fd;
    pthread_t thread;
    pthread_mutex_t lock;
    event_callback_t callback;
    void *arg;
    atomic_int enabled, control, quitting;
    hdmi_port_info_t port;
};

static int physical(const hdmi_cec_device_t *dev, uint16_t *addr) {
    const struct adapter *a = (const struct adapter *)dev;
    *addr = CEC_PHYS_ADDR_INVALID;
    return ioctl(a->fd, CEC_ADAP_G_PHYS_ADDR, addr) ? -errno : 0;
}

static int connected(const hdmi_cec_device_t *dev, int port) {
    uint16_t addr;
    return port == 1 && !physical(dev, &addr) && addr != CEC_PHYS_ADDR_INVALID;
}

static void clear(const hdmi_cec_device_t *dev) {
    struct cec_log_addrs empty = {0};
    ioctl(((const struct adapter *)dev)->fd, CEC_ADAP_S_LOG_ADDRS, &empty);
}

static int playback(int addr) { return addr == 4 || addr == 8 || addr == 11; }

// The kernel already performs collision checks. Let Android allocate only the
// playback address claimed by the kernel, including when it prefers address 8.
static int claim(const struct adapter *a) {
    struct cec_log_addrs la = {0};
    if (ioctl(a->fd, CEC_ADAP_G_LOG_ADDRS, &la)) return -errno;
    if (!la.num_log_addrs) {
        la.num_log_addrs = 1;
        la.cec_version = CEC_OP_CEC_VERSION_1_4;
        la.vendor_id = CEC_VENDOR_ID_NONE;
        la.log_addr_type[0] = CEC_LOG_ADDR_TYPE_PLAYBACK;
        la.primary_device_type[0] = CEC_OP_PRIM_DEVTYPE_PLAYBACK;
        la.all_device_types[0] = CEC_OP_ALL_DEVTYPE_PLAYBACK;
        strcpy(la.osd_name, "DecoLibre");
        if (ioctl(a->fd, CEC_ADAP_S_LOG_ADDRS, &la)) return -errno;
    }
    return la.num_log_addrs == 1 && playback(la.log_addr[0]) ? la.log_addr[0] : -EBUSY;
}

static int add(const hdmi_cec_device_t *dev, cec_logical_address_t addr) {
    const struct adapter *a = (const struct adapter *)dev;
    if (!playback(addr) || !a->enabled) return -EINVAL;
    return claim(a) == (int)addr ? 0 : -EBUSY;
}

static int transmit(const hdmi_cec_device_t *dev, const cec_message_t *msg) {
    const struct adapter *a = (const struct adapter *)dev;
    if (!a->enabled || !msg || msg->length >= CEC_MAX_MSG_SIZE ||
        (unsigned)msg->initiator > 15 || (unsigned)msg->destination > 15) return HDMI_RESULT_FAIL;
    if (!msg->length && msg->initiator == msg->destination && playback(msg->initiator)) {
        int own = claim(a);
        if (own < 0) return HDMI_RESULT_BUSY;
        return own == (int)msg->initiator ? HDMI_RESULT_NACK : HDMI_RESULT_SUCCESS;
    }
    struct cec_msg wire = { .len = msg->length + 1 };
    wire.msg[0] = (msg->initiator << 4) | msg->destination;
    memcpy(wire.msg + 1, msg->body, msg->length);
    if (ioctl(a->fd, CEC_TRANSMIT, &wire)) return errno == EBUSY ? HDMI_RESULT_BUSY : HDMI_RESULT_FAIL;
    if (wire.tx_status & CEC_TX_STATUS_OK) return HDMI_RESULT_SUCCESS;
    if (wire.tx_status & CEC_TX_STATUS_NACK) return HDMI_RESULT_NACK;
    return HDMI_RESULT_FAIL;
}

static void callback(const hdmi_cec_device_t *dev, event_callback_t fn, void *arg) {
    struct adapter *a = (struct adapter *)dev;
    pthread_mutex_lock(&a->lock);
    a->callback = fn;
    a->arg = arg;
    pthread_mutex_unlock(&a->lock);
}

static void emit(struct adapter *a, hdmi_event_t *event) {
    pthread_mutex_lock(&a->lock);
    event_callback_t fn = a->callback;
    void *arg = a->arg;
    pthread_mutex_unlock(&a->lock);
    if (fn && a->enabled) fn(event, arg);
}

static void receive(struct adapter *a, const struct cec_msg *wire) {
    if (!a->control || wire->len < 2 || wire->len > CEC_MAX_MSG_SIZE ||
        !(wire->rx_status & CEC_RX_STATUS_OK)) return;
    hdmi_event_t ev = { .type = HDMI_EVENT_CEC_MESSAGE, .dev = &a->api };
    ev.cec.initiator = wire->msg[0] >> 4;
    ev.cec.destination = wire->msg[0] & 15;
    ev.cec.length = wire->len - 1;
    memcpy(ev.cec.body, wire->msg + 1, ev.cec.length);
    emit(a, &ev);
}

static void *listen_cec(void *ptr) {
    struct adapter *a = ptr;
    uint16_t last = CEC_PHYS_ADDR_INVALID;
    while (!a->quitting) {
        struct pollfd p = { .fd = a->fd, .events = POLLIN | POLLPRI };
        int rc = poll(&p, 1, 400);
        if (rc < 0 && errno == EINTR) continue;
        if (rc < 0 || (p.revents & (POLLERR | POLLHUP | POLLNVAL))) break;
        if (p.revents & POLLPRI) {
            struct cec_event event = {0};
            if (!ioctl(a->fd, CEC_DQEVENT, &event) && event.event == CEC_EVENT_STATE_CHANGE &&
                event.state_change.phys_addr != last) {
                last = event.state_change.phys_addr;
                hdmi_event_t ev = { .type = HDMI_EVENT_HOT_PLUG, .dev = &a->api };
                ev.hotplug.port_id = 1;
                ev.hotplug.connected = last != CEC_PHYS_ADDR_INVALID;
                emit(a, &ev);
            }
        }
        if (p.revents & POLLIN) {
            struct cec_msg msg = { .timeout = 100 };
            if (!ioctl(a->fd, CEC_RECEIVE, &msg)) receive(a, &msg);
        }
    }
    return NULL;
}

static void version(const hdmi_cec_device_t *dev, int *v) { *v = CEC_OP_CEC_VERSION_1_4; }
static void vendor(const hdmi_cec_device_t *dev, uint32_t *id) { *id = 0xffffff; }
static void ports(const hdmi_cec_device_t *dev, hdmi_port_info_t **info, int *count) {
    struct adapter *a = (struct adapter *)dev;
    physical(dev, &a->port.physical_address);
    *info = &a->port;
    *count = 1;
}
static void option(const hdmi_cec_device_t *dev, int flag, int value) {
    struct adapter *a = (struct adapter *)dev;
    if (flag == HDMI_OPTION_SYSTEM_CEC_CONTROL) a->control = value;
    if (flag == HDMI_OPTION_ENABLE_CEC) {
        a->enabled = value;
        if (!value) clear(dev);
    }
}
static void arc(const hdmi_cec_device_t *dev, int port, int value) { /* Output only. */ }

static int release(hw_device_t *dev) {
    struct adapter *a = (struct adapter *)dev;
    a->quitting = 1;
    pthread_join(a->thread, NULL);
    clear(&a->api);
    close(a->fd);
    pthread_mutex_destroy(&a->lock);
    free(a);
    return 0;
}

static int init(const hw_module_t *module, const char *id, hw_device_t **out) {
    if (strcmp(id, HDMI_CEC_HARDWARE_INTERFACE)) return -EINVAL;
    int fd = open("/dev/cec0", O_RDWR | O_CLOEXEC);
    if (fd < 0) return -errno;
    uint32_t mode = CEC_MODE_EXCL_INITIATOR | CEC_MODE_EXCL_FOLLOWER_PASSTHRU;
    if (ioctl(fd, CEC_S_MODE, &mode)) { int err = errno; close(fd); return -err; }
    struct adapter *a = calloc(1, sizeof(*a));
    if (!a) { close(fd); return -ENOMEM; }
    a->fd = fd;
    a->enabled = 1;
    a->control = 1;
    a->port = (hdmi_port_info_t){ .type = HDMI_OUTPUT, .port_id = 1, .cec_supported = 1 };
    a->api = (hdmi_cec_device_t){
        .common = { .tag = HARDWARE_DEVICE_TAG, .version = HDMI_CEC_DEVICE_API_VERSION_1_0,
                    .module = (hw_module_t *)module, .close = release },
        .add_logical_address = add, .clear_logical_address = clear,
        .get_physical_address = physical, .send_message = transmit, .register_event_callback = callback,
        .get_version = version, .get_vendor_id = vendor, .get_port_info = ports,
        .set_option = option, .set_audio_return_channel = arc, .is_connected = connected
    };
    int rc = pthread_mutex_init(&a->lock, NULL);
    if (!rc) {
        rc = pthread_create(&a->thread, NULL, listen_cec, a);
        if (rc) pthread_mutex_destroy(&a->lock);
    }
    if (rc) { close(fd); free(a); return -rc; }
    *out = &a->api.common;
    return 0;
}

static hw_module_methods_t methods = { .open = init };
hdmi_module_t HAL_MODULE_INFO_SYM = { .common = {
    .tag = HARDWARE_MODULE_TAG, .module_api_version = HDMI_CEC_MODULE_API_VERSION_1_0,
    .hal_api_version = HARDWARE_HAL_API_VERSION, .id = HDMI_CEC_HARDWARE_MODULE_ID,
    .name = "DecoLibre Aurora CEC", .author = "DecoLibre", .methods = &methods
} };
