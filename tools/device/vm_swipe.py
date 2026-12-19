# -*- coding: utf-8 -*-
"""Inject a (slow) touch swipe into the dictpen VM via QMP."""
import json
import socket
import sys
import time

QMP_PORT = 4446
BTN_TOUCH = 330


class QMP:
    def __init__(self):
        self.s = socket.create_connection(('127.0.0.1', QMP_PORT), timeout=15)
        self.f = self.s.makefile('rwb')
        json.loads(self.f.readline().decode('utf-8', 'replace'))
        self.run({'execute': 'qmp_capabilities'})

    def run(self, cmd):
        self.f.write((json.dumps(cmd) + '\n').encode())
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                raise RuntimeError('qmp closed')
            obj = json.loads(line.decode('utf-8', 'replace'))
            if 'return' in obj or 'error' in obj:
                return obj

    def events(self, events):
        self.run({'execute': 'input-send-event', 'arguments': {'events': events}})


def ev(x, y, w, h):
    return [
        {'type': 'abs', 'data': {'axis': 'x', 'value': int(round(x * 32767 / w))}},
        {'type': 'abs', 'data': {'axis': 'y', 'value': int(round(y * 32767 / h))}},
    ]


def main():
    x1, y1, x2, y2 = [float(v) for v in sys.argv[1:5]]
    steps = int(sys.argv[5]) if len(sys.argv) > 5 else 20
    w, h = 640, 260
    touch = {'type': 'key', 'data': {'down': True, 'key': {'type': 'number', 'data': BTN_TOUCH}}}
    unttouch = {'type': 'key', 'data': {'down': False, 'key': {'type': 'number', 'data': BTN_TOUCH}}}
    btns = [{'type': 'btn', 'data': {'down': True, 'button': 'left'}}]
    unbtns = [{'type': 'btn', 'data': {'down': False, 'button': 'left'}}]

    q = QMP()
    start = ev(x1, y1, w, h)
    q.events([touch] + start)
    q.events(start)
    q.events(start)
    time.sleep(0.15)
    q.events(start + btns)
    time.sleep(0.15)
    for i in range(1, steps + 1):
        t = i / float(steps)
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        q.events(ev(x, y, w, h))
        time.sleep(0.03)
    time.sleep(0.15)
    q.events(unbtns + [unttouch])
    print('swipe (%s,%s)->(%s,%s) steps=%d' % (x1, y1, x2, y2, steps))


if __name__ == '__main__':
    main()
