
#!/bin/bash

set -Eeuo pipefail

BASE="/work"
INPUT_DIR="$BASE/input"
OUTPUT_DIR="$BASE/output"

mkdir -p "$INPUT_DIR" "$OUTPUT_DIR"

# =====================================
# 默认模式：avectorscope
# =====================================

MODE="avectorscope"

# =====================================
# 识别模式
# =====================================

if [ "$#" -gt 0 ]; then
    case "$1" in
        fireworks|showwaves|showspectrum|showfreqs|avectorscope)
            MODE="$1"
            shift
            ;;
    esac
fi

# =====================================
# FFmpeg 原生可视化
# =====================================


convert_ffmpeg() {

    local INPUT="$1"
    local OUTPUT="$2"
    local FILTER=""

    case "$MODE" in

        showwaves)
            FILTER="[0:a]aformat=channel_layouts=mono,showwaves=s=1280x720:mode=line:rate=30:scale=sqrt:colors=0x48c8ff,format=yuv420p[v]"
            ;;

        showspectrum)
            FILTER="[0:a]showspectrum=s=1280x720:mode=combined:color=rainbow:scale=log:fscale=log:slide=scroll,fps=30,format=yuv420p[v]"
            ;;

        showfreqs)
            FILTER="[0:a]aformat=channel_layouts=mono,showfreqs=s=1280x720:mode=line:ascale=log:fscale=log:win_size=2048,fps=30,format=yuv420p[v]"
            ;;

        avectorscope)
            FILTER="[0:a]avectorscope=s=720x720:draw=line:scale=sqrt,fps=30,format=yuv420p[v]"
            ;;

        *)
            echo "未知 FFmpeg 模式"
            return 1
            ;;
    esac

    ffmpeg -y -hide_banner \
        -filter_complex_threads 1 \
        -i "$INPUT" \
        -filter_complex "$FILTER" \
        -map "[v]" \
        -map 0:a:0 \
        -c:v libx264 \
        -threads:v 2 \
        -preset ultrafast \
        -crf 23 \
        -pix_fmt yuv420p \
        -c:a aac \
        -b:a 160k \
        -max_muxing_queue_size 1024 \
        -shortest \
        -movflags +faststart \
        "$OUTPUT"
}


# =====================================
# 处理单个音频
# =====================================

convert_audio() {

    local INPUT="$1"
    local FILENAME
    local OUTPUT

    FILENAME="$(basename "$INPUT")"
    OUTPUT="$OUTPUT_DIR/${FILENAME%.*}.mp4"

    echo
    echo "================================"
    echo "输入: $FILENAME"
    echo "输出: $(basename "$OUTPUT")"
    echo "模式: $MODE"
    echo "================================"

    if [ "$MODE" = "fireworks" ]; then

        python3 /work/fireworks.py \
            "$INPUT" \
            "$OUTPUT"

    else

        convert_ffmpeg "$INPUT" "$OUTPUT"

    fi

    echo "完成: $OUTPUT"
}

# =====================================
# 指定文件处理
# =====================================

if [ "$#" -gt 0 ]; then

    FILE="$INPUT_DIR/$1"

    if [ ! -f "$FILE" ]; then
        echo "错误：找不到文件 $FILE"
        exit 1
    fi

    convert_audio "$FILE"

else

    # =================================
    # 批量处理
    # =================================

    shopt -s nullglob nocaseglob

    FILES=(
        "$INPUT_DIR"/*.mp3
        "$INPUT_DIR"/*.wav
        "$INPUT_DIR"/*.m4a
        "$INPUT_DIR"/*.aac
        "$INPUT_DIR"/*.ogg
        "$INPUT_DIR"/*.opus
        "$INPUT_DIR"/*.flac
    )

    if [ "${#FILES[@]}" -eq 0 ]; then
        echo "input 目录没有找到音频文件"
        exit 1
    fi

    for FILE in "${FILES[@]}"; do
        convert_audio "$FILE"
    done

fi

echo
echo "全部处理完成！"
