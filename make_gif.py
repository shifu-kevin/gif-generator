#!/usr/bin/env python3
import os
import subprocess
import tempfile
from datetime import datetime
from PIL import Image

# 一次選多個資料夾
result = subprocess.run(
    ['osascript', '-e', '''
set folderList to choose folder with prompt "選擇資料夾（按住 Command 可多選）" with multiple selections allowed
set output to ""
repeat with f in folderList
    set output to output & POSIX path of f & linefeed
end repeat
return output
'''],
    capture_output=True, text=True
).stdout.strip()

if not result:
    print("沒有選擇資料夾"); exit()

folders = [f for f in result.strip().split('\n') if f.strip()]
print(f"共選了 {len(folders)} 個資料夾")

# 問秒數
r = subprocess.run(
    ['osascript', '-e', 'display dialog "每張圖片停留幾秒？" default answer "1.3" with title "GIF 設定"'],
    capture_output=True, text=True
).stdout.strip()
try:
    duration = float(r.split("text returned:")[1].strip())
except:
    duration = 1.3

print(f"每張停留 {duration} 秒")

success = 0
for folder in folders:
    if not folder.endswith('/'):
        folder += '/'

    imgs = sorted([f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
    if not imgs:
        print(f"跳過（沒有圖片）：{folder}")
        continue

    folder_name = os.path.basename(folder.rstrip('/'))
    print(f"\n處理：{folder_name}（{len(imgs)} 張）")

    with Image.open(os.path.join(folder, imgs[0])) as im:
        width, height = im.size

    output = os.path.join(folder.rstrip('/'), f"{folder_name}.gif")

    tmpdir = tempfile.mkdtemp()
    listfile = os.path.join(tmpdir, 'list.txt')
    with open(listfile, 'w') as f:
        for img in imgs:
            f.write(f"file '{folder}{img}'\n")
            f.write(f"duration {duration}\n")

    tmp_gif = os.path.join(tmpdir, 'tmp.gif')
    delay_cs = int(duration * 100)

    subprocess.run([
        '/opt/homebrew/bin/ffmpeg', '-y',
        '-f', 'concat', '-safe', '0', '-i', listfile,
        '-vf', f'fps=1/{duration},scale={width}:{height}:flags=lanczos,trim=end_frame={len(imgs)},split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=full[p];[s1][p]paletteuse=dither=floyd_steinberg',
        '-loop', '0',
        tmp_gif
    ], capture_output=True)

    with open(tmp_gif, 'rb') as f:
        data = bytearray(f.read())

    i = 0
    while i < len(data) - 5:
        if data[i] == 0x21 and data[i+1] == 0xF9 and data[i+2] == 0x04:
            data[i+4] = delay_cs & 0xFF
            data[i+5] = (delay_cs >> 8) & 0xFF
            i += 8
        else:
            i += 1

    with open(output, 'wb') as f:
        f.write(data)

    import shutil
    shutil.rmtree(tmpdir)
    print(f"完成：{output}")
    success += 1

subprocess.run(['osascript', '-e', f'display notification "共完成 {success} 個 GIF！" with title "完成 ✅"'])
subprocess.run(['open', folders[-1].rstrip('/')])
print(f"\n全部完成！共產出 {success} 個 GIF")
