
#!/bin/bash

set -Eeuo pipefail

BASE="/work"
INPUT_DIR="$BASE/input"
OUTPUT_DIR="$BASE/output"

mkdir -p "$INPUT_DIR" "$OUTPUT_DIR"

# =====================================
# 默认模式
# =====================================

MODE="waveform"

# =====================================
# 处理命令参数
# =====================================

if [ "$#" -gt 0 ]; then

    case "$1" in
        waveform|fireworks)
            MODE="$1"
            shift
            ;;
        *)
            MODE="waveform"
            ;;
    esac

fi

# =====================================
# 音频转换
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

    if [ "$MODE" = "waveform" ]; then

        echo "模式: 彩色波形"

        python3 /work/waveform.py \
            "$INPUT" \
            "$OUTPUT"

    elif [ "$MODE" = "fireworks" ]; then

        echo "模式: 音乐烟花"

        python3 /work/fireworks.py \
            "$INPUT" \
            "$OUTPUT"

    fi

    echo "完成: $OUTPUT"
    echo "================================"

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
