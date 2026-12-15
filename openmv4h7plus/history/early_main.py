"""第十四届“星火杯”赛题二正式视觉脚本（OpenMV4 H7 Plus）。

功能：
  1. 交通转向指示牌识别（深蓝圆牌 + 白箭头 → $TURN:L# / $TURN:R#）
  2. 四色物块顺序识别（红/绿/蓝/黄 → $COLOR:n,R-G-B-Y#）
  3. 车库 P 牌识别（深蓝方牌 + 白色 P → $PARK:1,cx,area#）

接线（以装车总表为准）：
  - OpenMV P4 (UART3_TX) -> STM32 PA10 (USART1_RX)
  - OpenMV P5 (UART3_RX) -> STM32 PA9  (USART1_TX)
  - 两板 GND 共地；P7 / P8 不再接舵机，云台由 STM32 PB8 / PB9 控制。
  - 不使用 OpenMV SPI LCD，四色结果由 STM32 I2C OLED 显示。

串口协议（115200 8N1，帧以 $ 开始、# 结束，附 \\r\\n）：
  STM32 -> OpenMV:
    $CMD:IDLE#   空闲（停止识别）
    $CMD:TURN#   清空转向并开始转向牌识别
    $CMD:COLOR#  清空颜色并开始四色计数
    $CMD:PARK#   清空 P 牌状态并开始 P 牌识别
    $CMD:RESET#  复位全部状态回 IDLE
    $CMD:QUERY#  查询当前模式与已锁存结果
  OpenMV -> STM32:
    $ACK:<MODE>#            模式切换确认
    $TURN:L# / $TURN:R#     转向确认结果
    $COLOR:<n>,<SEQ>#       每新增识别 1 块即时上报（如 $COLOR:4,R-G-B-Y#）
    $PARK:1,<cx>,<area>#    确认看到 P 牌（cx: -100~100，area: 像素数）
    $HB:<MODE>,<fps>#       每 500ms 一次心跳
"""

# ======================= 运行与调试开关 =======================
# "RACE"  : 比赛模式。上电进入 IDLE，由 STM32 发 $CMD:...# 切换任务；关闭调试绘图提速。
# "DEBUG" : 脱机调试模式。上电自动进入 DEBUG_INIT_TASK，并在 IDE 画面叠加识别细节。
MODE = "RACE"
DEBUG_INIT_TASK = "TURN"    # DEBUG 模式默认启动任务: "IDLE" / "TURN" / "COLOR" / "PARK"
AUTO_RESET_COLOR_MS = 3000  # 仅 DEBUG 模式下，色块记满后自动清空重测的间隔（ms）；0 关闭

# ======================= 摄像头参数 =======================
FRAME_SIZE = "QVGA"         # "QQVGA" (160x120) / "QVGA" (320x240) / "VGA" (640x480)
EXPOSURE_US = None          # 画面过亮发白时填固定曝光微秒（如 8000）；None = 自动后锁定
GAIN_DB = None              # 过亮时可填 0；None = 自动后锁定

# ======================= 颜色顺序参数（按 160x120 基准填写） =======================
# LAB 阈值 (L下, L上, A下, A上, B下, B上)，调试时对准白框看 LAB= 读数微调
TH_R = (12, 95, 25, 127, 8, 127)
TH_G = (12, 95, -128, -33, -5, 127)
TH_B = (8, 85, -35, 127, -128, -18)
TH_Y = (35, 100, -32, 24, 28, 127)

# 找不到色块时，按白框中心 9 点色相投票补充（起, 止；红色跨 0°）
HUE = ((335, 22), (78, 170), (190, 265), (36, 72))  # R, G, B, Y
VOTES = 8                   # 9 个采样点至少几个同色才算；填 10 关闭投票
MIN_SAT = 28                # 饱和度下限（%），低于该值视作灰/白

ROI = (72, 35, 16, 64)      # 采样白框 (x, y, w, h)
MIN_PIXELS = 80             # 色块最小像素数（按 160x120）
MIN_W, MIN_H = 6, 10
MIN_DENSITY = 0.45
CONFIRM = 3                 # 连续几帧同色记入一块
CLEAR = 3                   # 两块之间至少几帧空框
REQUIRE_GAP = True          # True: 两块间必须出现空框；块紧挨时改 False

# ======================= 转向牌参数（按 160x120 基准填写） =======================
# 深蓝圆牌 + 白箭头：通过比较箭头上半与下半白色像素平均 x 坐标判断左/右
TH_SIGN = (0, 50, -10, 60, -128, -10)   # 深蓝底；B 上限勿超过 -8 以免混入黑线
TH_ARROW = (55, 100, -25, 25, -25, 25)  # 白箭头
TURN_ROI = (0, 0, 160, 120)
TURN_MIN_PIXELS = 60        # 蓝牌最小像素（调大可过滤远处干扰）
TURN_MIN_DX = 0.08          # 箭头上下偏移门限（素材测试正确样本均 > 0.13）
TURN_CONFIRM = 5            # 连续几帧同一方向才确认

# ======================= 车库 P 牌参数（按 160x120 基准填写） =======================
# 深蓝方牌 + 白色 P 字：与圆牌相反，方牌的四个内角均应为深蓝色
TH_PARK_BG = TH_SIGN
TH_PARK_WHITE = TH_ARROW
PARK_ROI = (0, 0, 160, 120)
PARK_MIN_PIXELS = 70        # P 牌蓝色背景最小像素
PARK_WHITE_RATIO_MIN = 0.08 # 内部白色像素占比下限
PARK_WHITE_RATIO_MAX = 0.65 # 内部白色像素占比上限
PARK_CONFIRM = 4            # 连续几帧检测到 P 牌才确认
PARK_REPORT_INTERVAL_MS = 100  # 确认后持续回报坐标的最小周期

# ======================= 通信心跳周期 =======================
HB_INTERVAL_MS = 500

# ======================= 内部派生常量 =======================
DEBUG = MODE == "DEBUG"
LABELS = "RGBY"
SWATCHES = ((255, 0, 0), (0, 220, 0), (0, 80, 255), (255, 220, 0))
WHITE = (255, 255, 255)
EMPTY, MULTI = -1, -2

K = {"QQVGA": 1, "QVGA": 2, "VGA": 4}[FRAME_SIZE]
COLOR_TH = [TH_R, TH_G, TH_B, TH_Y]
CROI = tuple(v * K for v in ROI)
_sw, _sh = max(1, CROI[2] // 4), max(1, CROI[3] // 4)
SAMPLE = (CROI[0] + (CROI[2] - _sw) // 2, CROI[1] + (CROI[3] - _sh) // 2, _sw, _sh)
TROI = tuple(v * K for v in TURN_ROI)
PROI = tuple(v * K for v in PARK_ROI)

VALID_TASKS = ("IDLE", "TURN", "COLOR", "PARK")


def in_th(lab, th):
    return th[0] <= lab[0] <= th[1] and th[2] <= lab[1] <= th[3] and th[4] <= lab[2] <= th[5]


# ======================= 1. 颜色顺序识别 =======================
def blob_color(img):
    """白框内找色块：返回颜色索引 0~3；无返回 EMPTY；多色返回 MULTI。"""
    codes = 0
    px_th = MIN_PIXELS * K * K
    for b in img.find_blobs(COLOR_TH, roi=CROI, pixels_threshold=px_th,
                            area_threshold=px_th, merge=False):
        if b.w() >= MIN_W * K and b.h() >= MIN_H * K and b.density() >= MIN_DENSITY:
            codes |= b.code()
    if not codes:
        return EMPTY
    return (1, 2, 4, 8).index(codes) if codes in (1, 2, 4, 8) else MULTI


def hue_of(r, g, b):
    hi, lo = max(r, g, b), min(r, g, b)
    d = hi - lo
    if hi < 35 or d == 0 or d * 100 < MIN_SAT * hi:
        return None
    if hi == r:
        return (60 * (g - b) // d) % 360
    if hi == g:
        return 120 + 60 * (b - r) // d
    return 240 + 60 * (r - g) // d


def vote_color(img):
    x, y, w, h = SAMPLE
    votes = [0] * 4
    for row in (1, 3, 5):
        for col in (1, 3, 5):
            hue = hue_of(*img.get_pixel(x + col * w // 6, y + row * h // 6))
            if hue is None:
                continue
            for i, (a, b) in enumerate(HUE):
                if (a <= hue <= b) if a <= b else (hue >= a or hue <= b):
                    votes[i] += 1
                    break
    best = max(votes)
    return votes.index(best) if best >= VOTES else EMPTY


def detect_color(img):
    c = blob_color(img)
    if c != EMPTY:
        return c, "BLOB"
    c = vote_color(img)
    return c, ("VOTE" if c != EMPTY else "NONE")


class ColorCounter:
    def __init__(self):
        self.order = []
        self.last = EMPTY
        self.seen = EMPTY
        self.n = 0
        self.armed = True

    def full(self):
        return len(self.order) == 4

    def update(self, c):
        """喂入一帧结果，记入新色块时返回 True。"""
        if self.full():
            return False
        self.n = self.n + 1 if c == self.seen else 1
        self.seen = c
        if c == EMPTY and self.n >= CLEAR:
            self.last, self.armed = EMPTY, True
        ok = self.armed if REQUIRE_GAP else c != self.last
        if c >= 0 and ok and self.n >= CONFIRM:
            self.order.append(c)
            self.last, self.armed = c, False
            return True
        return False

    def seq_str(self):
        return "-".join(LABELS[i] for i in self.order) if self.order else "-"

    def frame_text(self):
        return "$COLOR:%d,%s#" % (len(self.order), self.seq_str())


# ======================= 2. 转向标志识别 =======================
def find_sign(img, to_lab):
    """找最大的深蓝色圆牌，四角为深蓝（方牌、蓝块）的候选会被排除。"""
    best = None
    px_th = TURN_MIN_PIXELS * K * K
    for b in img.find_blobs([TH_SIGN], roi=TROI, pixels_threshold=px_th,
                            area_threshold=px_th, merge=False):
        x, y, w, h = b.x(), b.y(), b.w(), b.h()
        if not 0.7 <= w / h <= 1.4:
            continue
        dx, dy = max(1, w // 10), max(1, h // 10)
        corners = ((x + dx, y + dy), (x + w - 1 - dx, y + dy),
                   (x + dx, y + h - 1 - dy), (x + w - 1 - dx, y + h - 1 - dy))
        if sum(in_th(to_lab(img.get_pixel(px, py)), TH_SIGN) for px, py in corners) > 1:
            continue
        if best is None or b.pixels() > best.pixels():
            best = b
    return best


def arrow_x(img, sign, top):
    """牌内上半或下半白色像素的平均 x；仅统计靠近圆心区域以避开外白边。"""
    x, y, w, h = sign.x(), sign.y(), sign.w(), sign.h()
    cx, cy = x + w / 2, y + h / 2
    half = (x, y, w, max(1, h // 2)) if top else (x, y + h // 2, w, max(1, h - h // 2))
    total = moment = 0
    for b in img.find_blobs([TH_ARROW], roi=half, pixels_threshold=2, area_threshold=2, merge=False):
        if (b.cx() - cx) ** 2 + (b.cy() - cy) ** 2 < (0.4 * w) ** 2:
            total += b.pixels()
            moment += b.cx() * b.pixels()
    return moment / total if total else None


def detect_turn(img, to_lab):
    """返回 ("L" / "R" / None, dx, sign_blob)。"""
    sign = find_sign(img, to_lab)
    if sign is None:
        return None, 0.0, None
    top, bottom = arrow_x(img, sign, True), arrow_x(img, sign, False)
    if top is None or bottom is None:
        return None, 0.0, sign
    dx = (top - bottom) / sign.w()
    if dx <= -TURN_MIN_DX:
        return "L", dx, sign
    if dx >= TURN_MIN_DX:
        return "R", dx, sign
    return None, dx, sign


class TurnFilter:
    def __init__(self):
        self.result = None
        self.seen = None
        self.n = 0

    def update(self, d):
        self.n = self.n + 1 if d == self.seen else 1
        self.seen = d
        if d is not None and self.n >= TURN_CONFIRM and d != self.result:
            self.result = d
            return True
        return False

    def frame_text(self):
        return "$TURN:%s#" % (self.result or "-")


# ======================= 3. 车库 P 牌识别 =======================
def detect_park(img, to_lab):
    """找最大的深蓝色方牌（四角大多为深蓝，且内部含明显白色 P 字）。

    返回 (found_bool, cx_pct, area_px, blob_or_None)。
      cx_pct: -100（最左）~ 0（正中）~ +100（最右）
    """
    best = None
    best_area = 0
    px_th = PARK_MIN_PIXELS * K * K
    for b in img.find_blobs([TH_PARK_BG], roi=PROI, pixels_threshold=px_th,
                            area_threshold=px_th, merge=False):
        x, y, w, h = b.x(), b.y(), b.w(), b.h()
        if w < 10 * K or h < 10 * K:
            continue
        if not 0.60 <= w / h <= 1.50:
            continue
        # 方牌特征：内缩 12% 的四个角至少有 3 个落在深蓝阈值内
        dx, dy = max(1, w // 8), max(1, h // 8)
        corners = ((x + dx, y + dy), (x + w - 1 - dx, y + dy),
                   (x + dx, y + h - 1 - dy), (x + w - 1 - dx, y + h - 1 - dy))
        blue_corners = sum(in_th(to_lab(img.get_pixel(px, py)), TH_PARK_BG) for px, py in corners)
        if blue_corners < 3:
            continue
        # 牌内中心区域应包含白色 P 字
        ix, iy = x + w // 6, y + h // 6
        iw, ih = max(2, w - 2 * (w // 6)), max(2, h - 2 * (h // 6))
        white_px = 0
        for wb in img.find_blobs([TH_PARK_WHITE], roi=(ix, iy, iw, ih),
                                 pixels_threshold=3, area_threshold=3, merge=False):
            white_px += wb.pixels()
        ratio = white_px / float(iw * ih)
        if not (PARK_WHITE_RATIO_MIN <= ratio <= PARK_WHITE_RATIO_MAX):
            continue
        area = w * h
        if area > best_area:
            best_area = area
            best = b

    if best is None:
        return False, 0, 0, None
    half_w = img.width() / 2.0
    cx_pct = int(round((best.cx() - half_w) * 100.0 / half_w))
    cx_pct = max(-100, min(100, cx_pct))
    return True, cx_pct, best.pixels(), best


class ParkFilter:
    def __init__(self):
        self.confirmed = False
        self.hits = 0
        self.cx_pct = 0
        self.area = 0

    def update(self, found, cx_pct, area):
        if found:
            self.hits += 1
            self.cx_pct = cx_pct
            self.area = area
            if self.hits >= PARK_CONFIRM:
                self.confirmed = True
                return True
        else:
            self.hits = 0
        return False

    def frame_text(self):
        return "$PARK:%d,%d,%d#" % (1 if self.confirmed else 0, self.cx_pct, self.area)


# ======================= 串口协议状态机 =======================
class VisionApp:
    def __init__(self, init_task="IDLE"):
        self._buf = bytearray()
        self.task = init_task if init_task in VALID_TASKS else "IDLE"
        self.reset_all(keep_task=True)

    def reset_all(self, keep_task=False):
        if not keep_task:
            self.task = "IDLE"
        self.counter = ColorCounter()
        self.turn = TurnFilter()
        self.park = ParkFilter()

    def _handle_frame(self, frame):
        replies = []
        upper = frame.strip().upper()
        if upper.startswith("CMD:"):
            cmd = upper[4:]
            if cmd == "RESET":
                self.reset_all(keep_task=False)
                replies.append("$ACK:IDLE#")
            elif cmd == "QUERY":
                replies.append("$ACK:%s#" % self.task)
                if self.turn.result is not None:
                    replies.append(self.turn.frame_text())
                if self.counter.order:
                    replies.append(self.counter.frame_text())
                if self.park.confirmed:
                    replies.append(self.park.frame_text())
            elif cmd in VALID_TASKS:
                self.task = cmd
                if cmd == "TURN":
                    self.turn = TurnFilter()
                elif cmd == "COLOR":
                    self.counter = ColorCounter()
                elif cmd == "PARK":
                    self.park = ParkFilter()
                replies.append("$ACK:%s#" % self.task)
        return replies

    def feed(self, data):
        """喂入串口字节流，提取 $...# 帧并返回应答帧列表。"""
        replies = []
        for ch in data:
            if ch == ord("$"):
                self._buf = bytearray()
            elif ch == ord("#"):
                if self._buf:
                    try:
                        frame = self._buf.decode("ascii")
                    except Exception:
                        frame = ""
                    self._buf = bytearray()
                    if frame:
                        replies.extend(self._handle_frame(frame))
            elif len(self._buf) < 48:
                if ch not in (10, 13):  # 忽略 \n \r
                    self._buf.append(ch)
            else:
                self._buf = bytearray()
        return replies


# ======================= 调试绘图 =======================
def draw_color_debug(img, c, how, counter):
    s = img.get_statistics(roi=SAMPLE)
    name = LABELS[c] if c >= 0 else ("MULTI" if c == MULTI else "-")
    img.draw_rectangle(SAMPLE, color=WHITE)
    img.draw_rectangle(CROI, color=WHITE)
    img.draw_rectangle((0, 0, 128, 30), color=(0, 0, 0), fill=True)
    for i in range(4):
        lbl = "-"
        if i < len(counter.order):
            img.draw_rectangle((32 * i, 21, 28, 7), color=SWATCHES[counter.order[i]], fill=True)
            lbl = LABELS[counter.order[i]]
        img.draw_string(32 * i + 6, 2, lbl, color=WHITE, scale=2)
    img.draw_string(0, img.height() - 12, "NOW=%s %s LAB=%d,%d,%d" %
                    (name, how, s.l_median(), s.a_median(), s.b_median()), color=WHITE)


def draw_turn_debug(img, d, dx, sign, tf):
    if sign is not None:
        img.draw_rectangle(sign.rect(), color=(255, 0, 255))
        img.draw_line(sign.x(), sign.cy(), sign.x() + sign.w(), sign.cy(), color=(255, 0, 255))
    img.draw_string(img.width() - 120, 34, "SEE=%s %+.2f" % (d or "-", dx), color=WHITE)
    img.draw_string(img.width() - 120, 46, tf.frame_text(), color=WHITE)


def draw_park_debug(img, found, cx_pct, area, blob, pf):
    if blob is not None:
        img.draw_rectangle(blob.rect(), color=(0, 255, 255))
    img.draw_string(0, 34, "P=%d cx=%+d a=%d" % (1 if found else 0, cx_pct, area), color=WHITE)
    img.draw_string(0, 46, pf.frame_text(), color=WHITE)


# ======================= 摄像头初始化与主循环 =======================
def setup_camera(sensor):
    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(getattr(sensor, FRAME_SIZE))
    sensor.skip_frames(time=2000)
    sensor.set_auto_whitebal(False)
    if GAIN_DB is None:
        sensor.set_auto_gain(False)
    else:
        sensor.set_auto_gain(False, gain_db=GAIN_DB)
    if EXPOSURE_US:
        sensor.set_auto_exposure(False, exposure_us=EXPOSURE_US)
    else:
        sensor.set_auto_exposure(False)
    sensor.skip_frames(time=300)
    return "EXP=%d GAIN=%.0f" % (sensor.get_exposure_us(), sensor.get_gain_db())


def main():
    import sensor
    import image
    import time
    from pyb import UART

    cam = setup_camera(sensor)
    init_task = DEBUG_INIT_TASK if DEBUG else "IDLE"
    print("OFFICIAL MODE=%s TASK=%s %s" % (MODE, init_task, cam))

    uart = UART(3, 115200, timeout_char=0)
    clock = time.clock()
    app = VisionApp(init_task=init_task)

    last_hb = time.ticks_ms()
    last_park_tx = 0
    color_full_at = None

    def send(text):
        if DEBUG:
            print(text)
        uart.write(text + "\r\n")

    send("$ACK:%s#" % app.task)

    while True:
        clock.tick()
        now = time.ticks_ms()
        img = sensor.snapshot()

        if uart.any():
            raw = uart.read()
            if raw:
                for rep in app.feed(raw):
                    send(rep)
                if app.task == "COLOR":
                    color_full_at = None

        task = app.task

        if task == "TURN":
            d, dx, sign = detect_turn(img, image.rgb_to_lab)
            if app.turn.update(d):
                send(app.turn.frame_text())
            if DEBUG:
                draw_turn_debug(img, d, dx, sign, app.turn)

        elif task == "COLOR":
            counter = app.counter
            if not counter.full() or DEBUG:
                c, how = detect_color(img)
                if not counter.full() and counter.update(c):
                    send(counter.frame_text())
                    if counter.full():
                        color_full_at = now
                if DEBUG:
                    draw_color_debug(img, c, how, counter)
            if DEBUG and AUTO_RESET_COLOR_MS and color_full_at is not None and \
                    time.ticks_diff(now, color_full_at) > AUTO_RESET_COLOR_MS:
                app.counter = ColorCounter()
                color_full_at = None
                print("DEBUG AUTO RESET COLOR")

        elif task == "PARK":
            found, cx_pct, area, blob = detect_park(img, image.rgb_to_lab)
            if app.park.update(found, cx_pct, area):
                if time.ticks_diff(now, last_park_tx) >= PARK_REPORT_INTERVAL_MS:
                    send(app.park.frame_text())
                    last_park_tx = now
            if DEBUG:
                draw_park_debug(img, found, cx_pct, area, blob, app.park)

        if time.ticks_diff(now, last_hb) >= HB_INTERVAL_MS:
            last_hb = now
            send("$HB:%s,%d#" % (task, int(clock.fps())))

        if DEBUG:
            img.draw_string(0, img.height() - 24, "%s FPS=%.0f %s" %
                            (task, clock.fps(), cam), color=WHITE)


if __name__ == "__main__":
    main()
