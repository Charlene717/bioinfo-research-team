# 操作教學影片

給老師的互動網頁，光寄檔案多半不會被打開。附一支兩三分鐘、不用配音、看字幕就懂的
操作影片，打開率差很多。

錄法是用 Playwright 開著成品 HTML 自動操作、字幕層在錄影時才注入頁面，
**網頁本身一個字都沒有被改**。

## 檔案

`assets/video/` 底下：

| 檔 | 作用 |
|---|---|
| `rec.js` | 錄影外殼：開瀏覽器、開站、注入字幕層、提供 `cap`／`title`／`tab`／`scrollCard` 等動作，最後印出 page error 數 |
| `cap.js` | 字幕／提示框／片頭卡的 CSS |
| `script.template.js` | 分鏡腳本樣板 —— 每個專案只要改這一個 |

```bash
npm ls playwright || npm i playwright        # 容器裡通常已經有
cp assets/video/*.js <工作目錄>/
cp script.template.js script.js              # 改這份
node rec.js /abs/path/成品.html ./raw
```

跑完 `./raw/` 裡會有一個 webm。`ERR 0 []` 才算過，有 page error 先修網頁。

## 轉成 mp4

```bash
# 原速
ffmpeg -i raw/*.webm -c:v libx264 -preset slow -crf 23 \
       -pix_fmt yuv420p -movflags +faststart -r 25 out.mp4
# 兩倍速（字幕停留時間也會減半）
ffmpeg -i raw/*.webm -filter:v "setpts=0.5*PTS" -c:v libx264 -preset slow -crf 23 \
       -pix_fmt yuv420p -movflags +faststart -r 25 out2x.mp4
```

兩倍速是**轉檔時**做的，不必重錄。覺得字幕太趕就把 `setpts` 拿掉重轉，或用 `0.667`（1.5 倍）。
一支 2 分 50 秒、1600×1000 的片大約 13 MB。

這支教學影片是一鏡到底，所以一次轉檔就結束。如果之後要做**分段剪接**的影片——多個場景、
轉場、配樂、片頭片尾——轉檔與合併的紀律見內建的 `video-making` 技能：場景各自成檔再用
concat demuxer `-c copy` 合併（在成品之間做淡入淡出會把整支重壓兩次）、暫存檔名跑完
才改名（中斷的轉檔會留下一個短檔而且還播得動）、換配樂或改結尾用 `-c:v copy` 不要重壓畫面。

## 檢查：看幾張靜止畫面就好

不要整支重看。挑關鍵時間點抽單格出來看：

```bash
for t in 128 146; do ffmpeg -v error -ss $t -i raw/*.webm -frames:v 1 -y /tmp/c$t.png; done
```

`-ss` 放在 `-i` 前面才會快。要確認的是：字幕講的那張卡片**真的在畫面上**、
操作**真的有造成變化**（熱圖變長、表格列數變多）。

## 坑

**影片一定要在網頁完全定稿之後才錄。** 錄過一版在圖例修好之前，第 34 秒剛好拍到壞掉的圖例。
網頁改了標題、改了圖，就要重錄，沒有例外。

**字幕要跟當下的畫面對得上。** 字幕說「挑一條訊號路徑」、畫面停在另一張卡，看的人會以為自己看錯。
每段 `cap()` 之前先 `scrollCard()` 捲到那張卡。

**多選標籤要用 `addChips`，不要先抓元素再點。** 卡片每選一次就重繪，先抓的控制碼會失效
（Playwright 會丟 "Element is not attached to the DOM"）；而且預設已經選起來的項目再點就是取消，
畫面毫無變化。`addChips` 每次都在頁面上依文字重找，而且跳過已選的。名字打錯會在 log 印
`nochip`，不會默默失敗——**跑完要看 log**。

**示範要挑看得出效果的例子。** 選了一個只有 4 顆氣泡的 pathway，觀眾看不出這張圖在幹嘛；
換成 209 個格子、25 對的組合就清楚了。

**短表不要留篩選框**，影片裡也會被看到。

## 要給老師時

影片放在成品 HTML 旁邊（`00_Interactive_Results\`），檔名寫清楚是什麼、哪一天的。
`rec.js`／`cap.js`／`script.js` 連同錄影說明放同層的 `_source\video\`，下次才改得動。
