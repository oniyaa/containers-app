
#!/usr/bin/env python3

import sys
import os
import math
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# ============================================================
# 基础参数
# ============================================================

WIDTH = 1280
HEIGHT = 720
FPS = 30

AUDIO_RATE = 22050

BACKGROUND = (5, 5, 12)

# 烟花数量
MAX_ROCKETS = 3

# 火箭速度
LAUNCH_SPEED_MIN = 8
LAUNCH_SPEED_MAX = 12

# 火箭爆炸高度
LAUNCH_HEIGHT_MIN = 220
LAUNCH_HEIGHT_MAX = 450

# 粒子数量
PARTICLE_MIN = 100
PARTICLE_MAX = 180

# 粒子寿命
PARTICLE_LIFE_MIN = 35
PARTICLE_LIFE_MAX = 75

# 粒子重力
GRAVITY = 0.075

# 粒子阻力
FRICTION = 0.985

# 背景残影衰减
TRAIL_FADE = 0.12

# 鼓点检测
BEAT_PERCENTILE = 88
BEAT_THRESHOLD = 0.75
MIN_INTERVAL = 36

# 烟花持久显示
PERSISTENT_FIREWORKS = True

# 是否保留粒子拖尾
PERSISTENT_TRAILS = True

# ============================================================
# Glow 光晕参数
# ============================================================

GLOW_SCALE = 0.5

GLOW_RADIUS = 12
GLOW_STRENGTH = 0.75
GLOW_BLUR = 4

CORE_RADIUS = 2

# ============================================================
# 烟花颜色
# ============================================================

COLORS = [
    (255, 190, 80),
    (255, 110, 70),
    (100, 180, 255),
    (180, 100, 255),
    (255, 220, 120),
    (255, 100, 150),
]


# ============================================================
# 获取音频时长
# ============================================================

def get_duration(audio_path):

    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path
        ],
        capture_output=True,
        text=True,
        check=True
    )

    return float(result.stdout.strip())


# ============================================================
# 解码音频
# ============================================================

def decode_audio(audio_path):

    result = subprocess.run(
        [
            "ffmpeg",
            "-v", "error",
            "-i", audio_path,
            "-ac", "1",
            "-ar", str(AUDIO_RATE),
            "-f", "f32le",
            "pipe:1"
        ],
        stdout=subprocess.PIPE,
        check=True
    )

    return np.frombuffer(
        result.stdout,
        dtype=np.float32
    )


# ============================================================
# 音乐节奏检测
# ============================================================

def detect_beats(audio):

    window = 2048
    hop = int(AUDIO_RATE / FPS)

    scores = []

    previous = None

    for start in range(0, len(audio) - window, hop):

        segment = audio[start:start + window]

        spectrum = np.abs(
            np.fft.rfft(segment * np.hanning(window))
        )

        # 主要关注低频鼓点
        low_frequency = spectrum[3:19]

        if previous is None:
            score = 0
        else:
            difference = np.maximum(
                low_frequency - previous,
                0
            )

            score = np.sum(difference)

        scores.append(score)

        previous = low_frequency

    scores = np.array(scores)

    if len(scores) == 0:
        return {}

    threshold = (
        np.percentile(scores, BEAT_PERCENTILE)
        * BEAT_THRESHOLD
    )

    beats = {}

    last_beat = -MIN_INTERVAL

    for i, score in enumerate(scores):

        if score > threshold and i - last_beat >= MIN_INTERVAL:

            strength = min(
                score / (threshold + 1e-8),
                2.5
            )

            beats[i] = strength

            last_beat = i

    return beats


# ============================================================
# 创建火箭
# ============================================================

def create_rocket(strength=1.0):

    x = random.randint(
        int(WIDTH * 0.15),
        int(WIDTH * 0.85)
    )

    target_y = random.randint(
        HEIGHT - LAUNCH_HEIGHT_MAX,
        HEIGHT - LAUNCH_HEIGHT_MIN
    )

    speed = random.uniform(
        LAUNCH_SPEED_MIN,
        LAUNCH_SPEED_MAX
    )

    return {
        "x": float(x),
        "y": float(HEIGHT),
        "target_y": float(target_y),
        "speed": speed,
        "strength": strength,
        "trail": [],
        "color": random.choice(COLORS)
    }


# ============================================================
# 创建爆炸粒子
# ============================================================

def create_particles(rocket):

    particles = []

    count = int(
        random.randint(PARTICLE_MIN, PARTICLE_MAX)
        * min(rocket["strength"], 1.5)
    )

    center_x = rocket["x"]
    center_y = rocket["y"]

    color = rocket["color"]

    for _ in range(count):

        angle = random.uniform(0, math.pi * 2)

        speed = random.uniform(1.5, 6.5)

        life = random.randint(
            PARTICLE_LIFE_MIN,
            PARTICLE_LIFE_MAX
        )

        particles.append({
            "x": center_x,
            "y": center_y,

            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,

            "life": life,
            "max_life": life,

            "color": color,

            "trail": []
        })

    return particles


# ============================================================
# 更新火箭
# ============================================================

def update_rockets(rockets, particles):

    alive = []

    for rocket in rockets:

        rocket["y"] -= rocket["speed"]

        rocket["trail"].append(
            (rocket["x"], rocket["y"])
        )

        if len(rocket["trail"]) > 16:
            rocket["trail"].pop(0)

        if rocket["y"] <= rocket["target_y"]:

            particles.extend(
                create_particles(rocket)
            )

        else:
            alive.append(rocket)

    return alive


# ============================================================
# 更新粒子
# ============================================================


def update_particles(particles):

    alive = []

    for p in particles:

        if PERSISTENT_FIREWORKS:
            # 永久保留位置，不再消失
            p["life"] = p["max_life"]

            if PERSISTENT_TRAILS:
                p["trail"].append(
                    (p["x"], p["y"])
                )

                if len(p["trail"]) > 6:
                    p["trail"].pop(0)

                # 继续运动
                p["x"] += p["vx"]
                p["y"] += p["vy"]

                p["vy"] += GRAVITY

                p["vx"] *= FRICTION
                p["vy"] *= FRICTION

            alive.append(p)

        else:
            p["x"] += p["vx"]
            p["y"] += p["vy"]

            p["vy"] += GRAVITY
            p["vx"] *= FRICTION
            p["vy"] *= FRICTION

            p["life"] -= 1

            if p["life"] > 0:
                alive.append(p)

    return alive

# ============================================================
# 绘制 Glow 光晕
# ============================================================

def draw_glow(canvas, particles, rockets):

    small_width = int(WIDTH * GLOW_SCALE)
    small_height = int(HEIGHT * GLOW_SCALE)

    glow = Image.new(
        "RGBA",
        (small_width, small_height),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(glow)

    # 粒子光晕
    for p in particles:

        fade = p["life"] / p["max_life"]

        x = int(p["x"] * GLOW_SCALE)
        y = int(p["y"] * GLOW_SCALE)

        radius = max(
            1,
            int(GLOW_RADIUS * fade * GLOW_SCALE)
        )

        color = p["color"]

        alpha = int(
            255 * fade * GLOW_STRENGTH
        )

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(
                color[0],
                color[1],
                color[2],
                alpha
            )
        )

    # 火箭光晕
    for rocket in rockets:

        x = int(rocket["x"] * GLOW_SCALE)
        y = int(rocket["y"] * GLOW_SCALE)

        radius = int(10 * GLOW_SCALE)

        color = rocket["color"]

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(
                color[0],
                color[1],
                color[2],
                220
            )
        )

    # 模糊产生光晕
    glow = glow.filter(
        ImageFilter.GaussianBlur(GLOW_BLUR)
    )

    # 放大回原始尺寸
    glow = glow.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.BILINEAR
    )

    canvas = Image.alpha_composite(
        canvas.convert("RGBA"),
        glow
    )

    return canvas


# ============================================================
# 绘制粒子核心和拖尾
# ============================================================

def draw_particles(draw, particles):

    for p in particles:

        fade = p["life"] / p["max_life"]

        color = p["color"]

        x = int(p["x"])
        y = int(p["y"])

        # 粒子拖尾
        trail = p["trail"]

        if len(trail) > 1:

            for i in range(1, len(trail)):

                x1, y1 = trail[i - 1]
                x2, y2 = trail[i]

                alpha = i / len(trail)

                brightness = int(
                    255 * alpha * fade
                )

                trail_color = tuple(
                    int(c * alpha)
                    for c in color
                )

                draw.line(
                    (x1, y1, x2, y2),
                    fill=trail_color,
                    width=2
                )

        # 粒子亮色核心
        radius = max(
            1,
            int(CORE_RADIUS * fade + 0.5)
        )

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(255, 255, 255)
        )

        # 外层彩色核心
        draw.ellipse(
            (
                x - radius - 1,
                y - radius - 1,
                x + radius + 1,
                y + radius + 1
            ),
            fill=color
        )


# ============================================================
# 绘制火箭
# ============================================================

def draw_rockets(draw, rockets):

    for rocket in rockets:

        trail = rocket["trail"]

        color = rocket["color"]

        if len(trail) > 1:

            draw.line(
                trail,
                fill=color,
                width=3
            )

        x = int(rocket["x"])
        y = int(rocket["y"])

        draw.ellipse(
            (
                x - 3,
                y - 3,
                x + 3,
                y + 3
            ),
            fill=(255, 255, 255)
        )


# ============================================================
# 生成视频
# ============================================================

def generate_video(audio_path, output_path):

    print("正在读取音频...")

    duration = get_duration(audio_path)

    audio = decode_audio(audio_path)

    beats = detect_beats(audio)

    total_frames = int(duration * FPS)

    print(f"音频时长: {duration:.2f} 秒")
    print(f"检测到鼓点: {len(beats)}")
    print(f"视频帧数: {total_frames}")

    # FFmpeg 编码器
    encoder = subprocess.Popen(
        [
            "ffmpeg",
            "-y",

            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{WIDTH}x{HEIGHT}",
            "-r", str(FPS),
            "-i", "pipe:0",

            "-i", audio_path,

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
        ],
        stdin=subprocess.PIPE
    )

    rockets = []
    particles = []

    canvas = Image.new(
        "RGBA",
        (WIDTH, HEIGHT),
        BACKGROUND + (255,)
    )

    try:

        for frame in range(total_frames):


            # 鼓点触发火箭
            if (
                frame in beats
                and len(rockets) < MAX_ROCKETS
            ):

                strength = beats[frame]

                rockets.append(
                    create_rocket(strength)
                )

            # 更新动画
            rockets = update_rockets(
                rockets,
                particles
            )

            particles = update_particles(
                particles
            )

            # 绘制光晕
            canvas = draw_glow(
                canvas,
                particles,
                rockets
            )

            draw = ImageDraw.Draw(canvas)

            # 绘制烟花核心
            draw_rockets(draw, rockets)

            draw_particles(draw, particles)

            # 输出视频帧
            encoder.stdin.write(
                canvas.convert("RGB").tobytes()
            )

            if frame % FPS == 0:

                progress = frame / total_frames * 100

                print(
                    f"\r生成进度: {progress:.1f}%",
                    end="",
                    flush=True
                )

        print("\n正在完成视频编码...")

        encoder.stdin.close()

        return_code = encoder.wait()

        if return_code != 0:
            raise RuntimeError(
                f"FFmpeg 编码失败，退出代码: {return_code}"
            )

        print("视频生成成功！")
        print(f"输出文件: {output_path}")

    except Exception:

        if encoder.poll() is None:

            encoder.kill()

            encoder.wait()

        raise


# ============================================================
# 主程序
# ============================================================

def main():

    if len(sys.argv) < 3:

        print(
            "用法: python3 fireworks.py input.mp3 output.mp4"
        )

        sys.exit(1)

    audio_path = sys.argv[1]
    output_path = sys.argv[2]

    if not os.path.isfile(audio_path):

        print(f"错误：找不到音频文件 {audio_path}")

        sys.exit(1)

    os.makedirs(
        os.path.dirname(output_path) or ".",
        exist_ok=True
    )

    generate_video(
        audio_path,
        output_path
    )


if __name__ == "__main__":

    main()
