/*
 * tap_cvi.c v2 — 触摸屏点击注入（支持单点 / MT 两种协议，坐标可线性缩放）
 *
 * 用法:
 *   tap_cvi <x> <y> [dev] [xmax] [ymax] [mode]
 *     x/y      目标坐标（0..xmax / 0..ymax）
 *     dev      默认 /dev/input/event2
 *     xmax/ymax 触摸屏坐标上限，默认 1120/172（按 fb 旋转后的实际范围）
 *     mode     single | mt | both（默认 both）
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <linux/input.h>

static void emit(int fd, int type, int code, int val)
{
    struct input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.type = type;
    ev.code = code;
    ev.value = val;
    write(fd, &ev, sizeof(ev));
}

static void syn(int fd)
{
    emit(fd, EV_SYN, SYN_REPORT, 0);
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s <x> <y> [dev] [xmax] [ymax] [single|mt|both]\n", argv[0]);
        return 2;
    }

    int x = atoi(argv[1]);
    int y = atoi(argv[2]);
    const char *dev = (argc >= 4) ? argv[3] : "/dev/input/event2";
    int xmax = (argc >= 5) ? atoi(argv[4]) : 1120;
    int ymax = (argc >= 6) ? atoi(argv[5]) : 172;
    const char *mode = (argc >= 7) ? argv[6] : "both";

    int use_single = (strcmp(mode, "mt") != 0);
    int use_mt = (strcmp(mode, "single") != 0);

    int fd = open(dev, O_WRONLY);
    if (fd < 0) { perror("open"); return 1; }

    if (use_mt) {
        emit(fd, EV_ABS, ABS_MT_TRACKING_ID, 1);
        emit(fd, EV_ABS, ABS_MT_POSITION_X, x);
        emit(fd, EV_ABS, ABS_MT_POSITION_Y, y);
    }
    if (use_single) {
        emit(fd, EV_ABS, ABS_X, x);
        emit(fd, EV_ABS, ABS_Y, y);
        emit(fd, EV_KEY, BTN_TOUCH, 1);
    }
    syn(fd);
    usleep(80000);

    if (use_single) {
        emit(fd, EV_KEY, BTN_TOUCH, 0);
    }
    if (use_mt) {
        emit(fd, EV_ABS, ABS_MT_TRACKING_ID, -1);
    }
    syn(fd);

    close(fd);
    printf("tap x=%d y=%d dev=%s range=%dx%d mode=%s\n", x, y, dev, xmax, ymax, mode);
    return 0;
}
