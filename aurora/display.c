// Single HDMI connector, active primary plane, framebuffer retained at its source size.
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <fcntl.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <xf86drm.h>
#include <xf86drmMode.h>
#include "preview.h"
#include "edid.h"

struct screen {
    int fd;
    uint32_t connector, crtc, plane, mode_prop, w_prop, h_prop;
    uint64_t w, h;
    drmModeModeInfo old;
};

static uint32_t property(int fd, uint32_t id, uint32_t type, const char *name, uint64_t *value) {
    drmModeObjectPropertiesPtr props = drmModeObjectGetProperties(fd, id, type);
    if (!props) return 0;
    uint32_t result = 0;
    for (uint32_t i = 0; i < props->count_props && !result; ++i) {
        drmModePropertyPtr p = drmModeGetProperty(fd, props->props[i]);
        if (!p) continue;
        if (!strcmp(name, p->name)) {
            result = p->prop_id;
            if (value) *value = props->prop_values[i];
        }
        drmModeFreeProperty(p);
    }
    drmModeFreeObjectProperties(props);
    return result;
}

static void capabilities(int client, const struct screen *s) {
    int hdr = -1, formats = -1, depth = -1;
    uint64_t value = 0;
    if (property(s->fd, s->connector, DRM_MODE_OBJECT_CONNECTOR, "EDID", &value) && value) {
        drmModePropertyBlobPtr blob = drmModeGetPropertyBlob(s->fd, value);
        if (blob) {
            hdr = hdr_flags(blob->data, blob->length);
            drmModeFreePropertyBlob(blob);
        }
    }
    if (property(s->fd, s->connector, DRM_MODE_OBJECT_CONNECTOR, "hdmi_output_mode_capacity", &value))
        formats = value & 15;
    if (property(s->fd, s->connector, DRM_MODE_OBJECT_CONNECTOR, "hdmi_color_depth_capacity", &value))
        depth = value & 127;
    dprintf(client, "CAPS %d %d %d\n", formats, depth, hdr);
}

static drmModeConnectorPtr current(struct screen *s) {
    int fd = s->fd;
    if (drmSetClientCap(fd, DRM_CLIENT_CAP_ATOMIC, 1)) return NULL;
    drmModeResPtr r = drmModeGetResources(fd);
    if (!r) return NULL;
    drmModeConnectorPtr c = NULL;
    for (int i = 0; i < r->count_connectors; i++) {
        c = drmModeGetConnector(fd, r->connectors[i]);
        if (!c) continue;
        if (c->connector_type == DRM_MODE_CONNECTOR_HDMIA &&
            c->connection == DRM_MODE_CONNECTED && c->encoder_id && c->count_modes) break;
        drmModeFreeConnector(c);
        c = NULL;
    }
    drmModeFreeResources(r);
    if (!c) return NULL;
    s->connector = c->connector_id;
    drmModeEncoderPtr e = drmModeGetEncoder(fd, c->encoder_id);
    if (!e) goto fail;
    s->crtc = e->crtc_id;
    drmModeFreeEncoder(e);
    drmModeCrtcPtr cr = drmModeGetCrtc(fd, s->crtc);
    if (!cr) goto fail;
    uint32_t fb = cr->buffer_id;
    s->old = cr->mode;
    int valid = cr->mode_valid;
    drmModeFreeCrtc(cr);
    if (!valid || !fb) goto fail;
    drmModePlaneResPtr planes = drmModeGetPlaneResources(fd);
    if (!planes) goto fail;
    for (uint32_t i = 0; i < planes->count_planes; i++) {
        drmModePlanePtr p = drmModeGetPlane(fd, planes->planes[i]);
        if (!p) continue;
        uint64_t kind;
        if (p->crtc_id == s->crtc && p->fb_id == fb &&
            property(fd, p->plane_id, DRM_MODE_OBJECT_PLANE, "type", &kind) &&
            kind == DRM_PLANE_TYPE_PRIMARY) s->plane = p->plane_id;
        drmModeFreePlane(p);
    }
    drmModeFreePlaneResources(planes);
    if (!s->plane) goto fail;
    s->mode_prop = property(fd, s->crtc, DRM_MODE_OBJECT_CRTC, "MODE_ID", NULL);
    s->w_prop = property(fd, s->plane, DRM_MODE_OBJECT_PLANE, "CRTC_W", &s->w);
    s->h_prop = property(fd, s->plane, DRM_MODE_OBJECT_PLANE, "CRTC_H", &s->h);
    if (s->mode_prop && s->w_prop && s->h_prop && s->w && s->h) return c;
fail:
    drmModeFreeConnector(c);
    return NULL;
}

static int apply(struct screen *s, const drmModeModeInfo *mode, uint64_t w, uint64_t h, int test) {
    uint32_t blob;
    if (drmModeCreatePropertyBlob(s->fd, mode, sizeof(*mode), &blob)) return -1;
    drmModeAtomicReqPtr req = drmModeAtomicAlloc();
    int rc = -1;
    if (req) {
        if (drmModeAtomicAddProperty(req, s->crtc, s->mode_prop, blob) >= 0 &&
            drmModeAtomicAddProperty(req, s->plane, s->w_prop, w) >= 0 &&
            drmModeAtomicAddProperty(req, s->plane, s->h_prop, h) >= 0)
            rc = drmModeAtomicCommit(s->fd, req, DRM_MODE_ATOMIC_ALLOW_MODESET |
                                     (test ? DRM_MODE_ATOMIC_TEST_ONLY : 0), NULL);
        drmModeAtomicFree(req);
    }
    drmModeDestroyPropertyBlob(s->fd, blob);
    return rc;
}

static int refresh(const drmModeModeInfo *m) {
    uint64_t div = (uint64_t)m->htotal * m->vtotal;
    return div ? ((uint64_t)m->clock * 1000000 + div / 2) / div : 0;
}

static int eligible(const drmModeModeInfo *m, int automatic) {
    int rate = refresh(m);
    if (!m->hdisplay || !m->vdisplay || m->hdisplay > 3840 || m->vdisplay > 2160 ||
        (m->flags & (DRM_MODE_FLAG_INTERLACE | DRM_MODE_FLAG_DBLSCAN | DRM_MODE_FLAG_3D_MASK)) ||
        rate < 23000 || rate > 61000) return 0;
    return !automatic || (m->hdisplay <= 1920 && m->vdisplay <= 1080);
}

static int score(const drmModeModeInfo *m) {
    return ((m->type & DRM_MODE_TYPE_PREFERRED) ? 10000000 : 0) +
        m->hdisplay * m->vdisplay + refresh(m);
}

static int matches(int fd, uint32_t id, const drmModeModeInfo *m) {
    drmModeCrtcPtr cr = drmModeGetCrtc(fd, id);
    if (!cr) return 0;
    int ok = cr->mode_valid && cr->mode.hdisplay == m->hdisplay &&
        cr->mode.vdisplay == m->vdisplay && abs(refresh(&cr->mode) - refresh(m)) < 100;
    drmModeFreeCrtc(cr);
    return ok;
}

// One connection per command. Only choose modes returned by this connector.
static void transact(int client, struct screen *s, drmModeConnectorPtr c, const char *command) {
    int list = !strcmp(command, "LIST");
    if (list) {
        dprintf(client, "CURRENT %u %u %d\n", s->old.hdisplay, s->old.vdisplay, refresh(&s->old));
        capabilities(client, s);
    }
    const drmModeModeInfo *best = NULL, *choice = NULL;
    for (int i = 0; i < c->count_modes; i++) {
        const drmModeModeInfo *m = &c->modes[i];
        if (!eligible(m, 0) || apply(s, m, m->hdisplay, m->vdisplay, 1)) continue;
        char key[64];
        snprintf(key, sizeof(key), "%u %u %d", m->hdisplay, m->vdisplay, refresh(m));
        if (list) dprintf(client, "MODE %s\n", key);
        if (!strcmp(command, key) && !choice) choice = m;
        if (eligible(m, 1) && (!best || score(m) > score(best))) best = m;
    }
    if (list) {
        if (best) dprintf(client, "AUTO %u %u %d\n", best->hdisplay, best->vdisplay, refresh(best));
        dprintf(client, "END\n");
        return;
    }
    if (!strcmp(command, "AUTO")) choice = best;
    if (!choice || apply(s, &s->old, s->w, s->h, 1) ||
        apply(s, choice, choice->hdisplay, choice->vdisplay, 0)) {
        dprintf(client, "FAILED\n");
        return;
    }
    int64_t start = elapsed_ms();
    int64_t deadline = start + PREVIEW_MS;
    if (start >= 0 && matches(s->fd, s->crtc, choice) &&
        dprintf(client, "PREVIEW %lld\n", (long long)deadline) > 0 &&
        accepted(client, deadline) && matches(s->fd, s->crtc, choice)) {
        dprintf(client, "KEPT\n");
        return;
    }
    int restored = !apply(s, &s->old, s->w, s->h, 0) && matches(s->fd, s->crtc, &s->old);
    dprintf(client, "%s\n", restored ? "RESTORED" : "RESTORE_FAILED");
}

#ifndef DL_TEST
static void session(int client) {
    // Rockchip lastclose restores fbdev. Keep this descriptor across UI sessions.
    static int card = -1;
    struct ucred peer;
    socklen_t size = sizeof(peer);
    if (getsockopt(client, SOL_SOCKET, SO_PEERCRED, &peer, &size) || peer.uid != 1000) return;
    struct timeval limit = { .tv_sec = 1 };
    setsockopt(client, SOL_SOCKET, SO_SNDTIMEO, &limit, sizeof(limit));
    setsockopt(client, SOL_SOCKET, SO_RCVTIMEO, &limit, sizeof(limit));
    char cmd[64];
    for (size_t i = 0; i < sizeof(cmd); i++) {
        if (read(client, cmd + i, 1) != 1) return;
        if (cmd[i] != '\n') continue;
        cmd[i] = 0;
        if (card < 0) card = open("/dev/dri/card0", O_RDWR | O_CLOEXEC);
        struct screen s = { .fd = card };
        drmModeConnectorPtr c = s.fd >= 0 ? current(&s) : NULL;
        if (c) {
            transact(client, &s, c, cmd);
            drmModeFreeConnector(c);
        } else dprintf(client, "UNAVAILABLE\n");
        return;
    }
}

int main(void) {
    const char *socket = getenv("ANDROID_SOCKET_dlhdmi");
    if (!socket) return 1;
    int server = atoi(socket);
    if (listen(server, 2)) return 1;
    signal(SIGPIPE, SIG_IGN);
    for (;;) {
        int fd = accept(server, NULL, NULL);
        if (fd < 0) {
            if (errno == EINTR) continue;
            return 1;
        }
        session(fd);
        close(fd);
    }
}
#endif
