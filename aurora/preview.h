#pragma once
#include <errno.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

#define PREVIEW_MS 15000

static int64_t elapsed_ms(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_BOOTTIME, &t)) return -1;
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

// The TV settings process cannot extend the deadline or approve a stale preview.
static int accepted(int fd, int64_t deadline) {
    for (;;) {
        int64_t now = elapsed_ms();
        if (now < 0 || now >= deadline) return 0;
        struct pollfd p = { .fd = fd, .events = POLLIN };
        int rc = poll(&p, 1, (int)(deadline - now));
        if (rc < 0 && errno == EINTR) continue;
        if (rc <= 0 || p.revents != POLLIN) return 0;
        char answer;
        if (recv(fd, &answer, 1, MSG_DONTWAIT) != 1 || answer != 'Y') return 0;
        now = elapsed_ms();
        return now >= 0 && now < deadline;
    }
}
