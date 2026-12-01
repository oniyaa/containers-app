
#!/usr/bin/env python3

import sys
import subprocess
import numpy as np

from PIL import Image, ImageDraw, ImageFilter


# =====================================
# 基础参数
# =====================================

WIDTH = 1280
HEIGHT = 720
FPS = 30

SAMPLE_RATE = 48000

BACKGROUND = (5, 7, 16)

CENTER_Y = HEIGHT // 2

# 波形最大振幅
AMPLITUDE = 150

# 每帧显示的音频时间窗口
WINDOW_SECONDS = 1.5

# 波形采样点数量
POINTS = 600

# 波形振荡周期数量
WAVES = 4.0

# 光晕强度
GLOW_BLUR = 18
GLOW_ALPHA = 100

# 波形线宽
LINE_WIDTH = 3


# =====================================
# 颜色渐变
# =====================================

COLORS = [
    (35, 130, 255),    # 蓝色
    (115, 75, 255),    # 紫色
    (225, 65, 235),    # 粉色
    (255, 105, 125),   # 红粉色
    (255, 155, 65),    # 橙色
    (255, 225, 100),   # 黄色
]


def gradient_color(position):

    position = max(0.0, min(1.0, position))

    segment = position * (len(COLORS) - 1)

    index = int(segment)

    if index >= len(COLORS) - 1:
        return COLORS[-1]

    ratio = segment - index

    c1 = COLORS[index]
    c2 = COLORS[index + 1]

    return tuple(
        int(c1[i] * (1 - ratio) + c2[i] * ratio)
        for i in range(3)
    )


# =====================================
# 读取音频
# =====================================

def load_audio(path):

    print("正在解码音频...")

    command = [
        "ffmpeg",
        "-v", "error",
        "-i", path,
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "f32le",
        "pipe:1"
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        check=True
    )

    audio = np.frombuffer(
        result.stdout,
        dtype=np.float32
    ).copy()

    if len(audio) == 0:
        raise RuntimeError("音频数据为空")

    duration = len(audio) / SAMPLE_RATE

    print(f"音频时长: {duration:.2f} 秒")

    return audio, duration


# =====================================
# 计算平滑音量包络
# =====================================

def get_envelope(audio, start_time):

    window_size = int(WINDOW_SECONDS * SAMPLE_RATE)

    start = int(start_time * SAMPLE_RATE)
    end = start + window_size

    segment = audio[start:end]

    if len(segment) < window_size:
        segment = np.pad(
            segment,
            (0, window_size - len(segment))
        )

    # 将音频分成若干小段
    block_size = max(1, len(segment) // 100)

    usable = segment[:block_size * 100]

    blocks = usable.reshape(100, block_size)

    # RMS 音量包络
    envelope = np.sqrt(
        np.mean(blocks ** 2, axis=1)
    )

    # 平滑处理
    kernel = np.ones(7) / 7

    envelope = np.convolve(
        envelope,
        kernel,
        mode="same"
    )

    # 归一化，避免不同音频音量差异过大
    peak = np.percentile(envelope, 95)

    if peak > 0.0001:
        envelope = envelope / peak

    envelope = np.clip(envelope, 0, 1)

    # 插值成连续曲线
    x_old = np.linspace(0, 1, len(envelope))
    x_new = np.linspace(0, 1, POINTS)

    smooth = np.interp(
        x_new,
        x_old,
        envelope
    )

    return smooth


# =====================================
# 绘制彩色波形
# =====================================

def draw_waveform(envelope, frame_index):

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        BACKGROUND
    )

    glow = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        (0, 0, 0)
    )

    draw = ImageDraw.Draw(image)
    glow_draw = ImageDraw.Draw(glow)

    points = []

    # 波形缓慢变化
    phase = frame_index * 0.045

    for i in range(POINTS):

        x = int(i * WIDTH / (POINTS - 1))

        position = i / (POINTS - 1)

        # 使用平滑音量控制波形高度
        volume = envelope[i]

        # 让波形保持自然起伏
        wave = np.sin(
            position * WAVES * 2 * np.pi + phase
        )

        y = CENTER_Y - int(
            wave * volume * AMPLITUDE
        )

        points.append((x, y))

    # 分段绘制渐变颜色
    for i in range(len(points) - 1):

        color = gradient_color(
            i / (len(points) - 1)
        )

        p1 = points[i]
        p2 = points[i + 1]

        # 光晕底层
        glow_draw.line(
            [p1, p2],
            fill=color,
            width=18
        )

        # 主波形
        draw.line(
            [p1, p2],
            fill=color,
            width=LINE_WIDTH
        )

    # 柔和光晕
    glow = glow.filter(
        ImageFilter.GaussianBlur(GLOW_BLUR)
    )

    # 合成光晕和波形
    image = Image.blend(
        image,
        glow,
        0.65
    )

    return image


# =====================================
# 生成视频
# =====================================

def create_video(input_path, output_path):

    audio, duration = load_audio(input_path)

    total_frames = int(duration * FPS)

    print(f"视频帧数: {total_frames}")
    print("开始生成彩色波形...")

    command = [
        "ffmpeg",
        "-y",
        "-v", "error",

        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS),
        "-i", "pipe:0",

        "-i", input_path,

        "-map", "0:v:0",
        "-map", "1:a:0",

        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",

        "-c:a", "aac",
        "-b:a", "192k",

        "-shortest",
        "-movflags", "+faststart",

        output_path
    ]

    encoder = subprocess.Popen(
        command,
        stdin=subprocess.PIPE
    )

    try:

        for frame_index in range(total_frames):

            current_time = frame_index / FPS

            envelope = get_envelope(
                audio,
                current_time
            )

            image = draw_waveform(
                envelope,
                frame_index
            )

            encoder.stdin.write(
                image.tobytes()
            )

            if frame_index % FPS == 0:
                print(
                    f"\r进度: {current_time:.1f} / "
                    f"{duration:.1f} 秒",
                    end="",
                    flush=True
                )

        encoder.stdin.close()

        return_code = encoder.wait()

        if return_code != 0:
            raise RuntimeError(
                f"FFmpeg 编码失败，退出代码: {return_code}"
            )

    except Exception:

        if encoder.stdin and not encoder.stdin.closed:
            encoder.stdin.close()

        encoder.kill()
        encoder.wait()

        raise

    print("\n视频生成完成:")
    print(output_path)


# =====================================
# 程序入口
# =====================================

if __name__ == "__main__":

    if len(sys.argv) != 3:

        print(
            "用法: python3 waveform.py 输入音频 输出视频"
        )

        sys.exit(1)

    INPUT = sys.argv[1]
    OUTPUT = sys.argv[2]

    create_video(INPUT, OUTPUT)
