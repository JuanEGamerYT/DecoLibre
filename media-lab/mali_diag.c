#include <stdio.h>
#define DL_GPU_LOG(fmt, ...) printf("DLMedia " fmt "\n", __VA_ARGS__)
#include "mali_diag.h"

int main(void) {
    dlMaliDiagnostics();
    return 0;
}
