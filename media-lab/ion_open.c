// SPDX-License-Identifier: Apache-2.0
#include <fcntl.h>
int ion_open(void) {
    return open("/dev/ion", O_RDONLY | O_CLOEXEC);
}
