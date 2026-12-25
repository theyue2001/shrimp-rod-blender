# LADON（原 NAGA 180）— Behance 專案素材

握把的渲染圖，給作者自己上傳 Behance；這個資料夾只產出素材。現在交付的是**第二組**：

- `frames2/NN_*.jpg`：10 張上好字的圖（寬 2800 px：直式 2800×3500、橫式 2800×1575、方形 2800×2800）
- `frames2/cover_2134x1669.jpg`：Behance 封面（從 04 鱗片微距裁出來，正中央小字 `LADON`，下面更小的 `YUE.`）
- `renders2/NN_*.png`：沒有字的原圖

第一組（`renders/`、`frames/`，16:9，照作者自己的 KHIONE 專案一張一張對著做）作者 12-24 看過說「渲染排版太像酒瓶那個了」，要改參考 Behance 上觀看數高或有精選徽章的專案。第一組的檔案與腳本都留著，見「第一組」。

專案名稱 **LADON** 是 Claude 取的（作者要一個跟龍有關的新名字，不叫 NAGA 180），作者還沒確認；資料夾、模型與檔名仍沿用 NAGA 180。

換電腦或接手，先讀 [HANDOFF.md](HANDOFF.md)：現況、待辦、打光與材質的經驗。

## 現況（2026-12-24）

| 項目 | 狀態 |
| --- | --- |
| 第二組 10 張 `renders2/`、`frames2/` 與封面 | 完成（12-24 晚上）。每張看過縮小全圖與 100% 局部 |
| 竿身上的 TITAN logo 與 NAGA 180 字樣 | 第二組全部沒有（用 `model/naga180_v3_plain.blend`） |
| 竿身印刷那張（第一組的 08） | 拿掉。作者：「這張不需要，重點是後面的 3D 造型」 |
| 第一組 `renders/`、`frames/` | 作者退回（太像 KHIONE），留著沒刪 |
| 光影動畫（各段一個 GIF） | **五段渲完（12-25），在 `gif2/`**：作者選了 A、B、C、F、G，D（尾蓋）與 E（軸心）他不要。每段一個 10 MB 以下的 GIF 與一個 MP4。作者看過第一批後要 G 開合時整支旋轉，改完他回「這樣可以 幫我存到桌面」，已複製到 `~/Desktop/LADON 動畫/`。見「動畫」與 HANDOFF 待辦 3 |

## 第二組的圖

作者認可的標準仍是 [approved/standard_pattern_macro.png](approved/standard_pattern_macro.png)（鱗片鏤空微距）：深祖母綠有顆粒、暖橘光從背後穿過鱗片、冷色輪廓光、幾乎沒有正面補光。竿子上的燈和第一組完全一樣（`render_behance.mood`），改的是構圖與背景：

- 握把懸空，沒有地板、石頭、植物、陽光光束。
- 背景是同一個深綠色的漸層（`render_set2.backdrop`），只有鏡頭看得到，不照亮也不反射到竿子上。
- 多數是直式 4:5，握把直立或斜切出畫面。
- 竿身印刷不再是主角，所有圖都沒有 logo 與品名。

| 編號 | 檔案 | 尺寸 | 內容 |
| --- | --- | --- | --- |
| 封面 | 從 `renders2/04_scales.png` 裁 | 裁 2500×1955，縮成 2134×1669 | 作者 12-24 指定用 04 當封面。原本另外渲的 `renders2/00_cover.png`（握把斜切過畫面）不用了，檔案留著 |
| 01 | `renders2/01_hero.png` | 2800×3500 | 握把直立、尾端朝下、略傾，竿身從上方出畫面 |
| 02 | `renders2/02_pattern.png` | 2800×1575 | 作者認可的那張鱗片微距（同一組燈與鏡頭） |
| 03 | `renders2/03_duo.png` | 2800×3500 | 兩個配色頭尾相對排在同一條對角線上 |
| 04 | `renders2/04_scales.png` | 2800×3500 | 鱗片微距直式版：更近、鏡頭轉 40°、換一排鱗片朝前 |
| 05 | `renders2/05_cage.png` | 2800×3500 | 只有鱗片框（其他零件藏起來），看得出是中空的 |
| 06 | `renders2/06_axis.png` | 2800×2800 | 沿軸心看進鱗片框：圓周 5 片，一圈一圈退後 |
| 07 | `renders2/07_exploded.png` | 2800×3500 | 握把沿軸向拆開、直立，內管抽出一半 |
| 08 | `renders2/08_band.png` | 2800×3500 | 前金環與鱗片框起點特寫 |
| 09 | `renders2/09_butt.png` | 2800×1575 | 尾蓋與金色尾鈕（車削紋） |
| 10 | `renders2/10_final.png` | 2800×1575 | 兩支竿在黑色壓克力桌面上；桌面映出背景的深綠 |

腳本是 `render_set2.py`（每個鏡頭一個 `shot_*` 函式，燈與相機的工具沿用 `render_behance.py`）。02、09、10 直接用第一組的鏡頭設定，只換模型與背景。

### 參考的 Behance 專案

12-24 用 Behance 搜尋頁（依讚數排序）掃了 37 組關鍵字、約 850 個專案，挑有精選徽章、產品是細長或雕塑感造型的來看。觀看數是當天的數字：

| 專案 | 作者 | 觀看 | 徽章 | 學到的 |
| --- | --- | --- | --- | --- |
| [Nike Jewelry Collection Concept (CGI)](https://www.behance.net/gallery/177188861/Nike-Jewelry-Collection-Concept-%28CGI%29) | Leroy van Drie | 18,453 | CGI | 單一背景色、物件懸空、接著一連串造型微距，圖上沒有字 |
| [Hublot \| Time Lock](https://www.behance.net/gallery/215692991/Hublot-Time-Lock) | Egor Henglix | 11,725 | Visualization | 深色漸層背景、產品切出畫面的大特寫 |
| [M-Stick](https://www.behance.net/gallery/100476183/M-Stick) | Z GANG | 20,661 | Industrial Design | 細長產品用直式畫面、直立的爆炸圖、圖上只有一行小字 |
| [Art goes with time—Picasso Pen](https://www.behance.net/gallery/65675463/Art-goes-with-timePicasso-Pen) | Moen Wen、Doria Yong | 22,657 | Visualization | 兩支筆頭尾相對排在對角線上、深色純底 |
| [Product Renders](https://www.behance.net/gallery/202162061/Product-Renders) | Peter Tarka | 33,440 | Best of Behance、Visualization | 4:5 直式、一張一個物件、配色並排 |
| [mira - flashlight](https://www.behance.net/gallery/75901063/mira-flashlight) | Jonny Tran | 18,020 | Industrial Design | 角落的小標題、整支的直式收尾圖 |

只學版面的做法，沒有用它們的圖。搜尋「fishing rod」找到的釣竿專案觀看數都不高（看到最高的約 5,000），所以參考的是別種細長產品。

### 第二組畫面上的字

`make_frames2.py`，字與位置在開頭的 `FRAMES`。改完執行 `python make_frames2.py --cover`，幾秒鐘，不用重新渲染。

- 每張只有左下角一行小字（這張是什麼）和右下角的編號（`03 / 10`），大寫、字距拉開。沒有引號、沒有圓圈、畫面中間不放字。
- 02、04 的左下角被鱗片佔滿，兩行字都放右下角。
- 01 改放名稱：正中央小字 `LADON`、下面更小的 `YUE.`，做法和封面相同（作者 12-25 要求；原本在左上角大字）。字壓在握把上，後面墊一塊很淡的柔邊暗影（`HERO_DIM`，Claude 加的）。左下 `SHRIMP ROD HANDLE`，右下 `YUE. — 2026`。
- 07 爆炸圖在右邊列出零件名稱，各有一條細線連到零件（位置在 `PARTS`，是在正式渲染圖上量的；改了爆炸圖的構圖要重量）。名稱照模型裡的零件名（Front cone、Gold band、Scale frame、Inner tube、Butt cap、Cap button），沒有寫材質與尺寸。
- 封面：正中央 `LADON`（44 px，比內頁角落的小字大一點），下面一行更小的 `YUE.`（22 px）。作者先說「文字一樣小小的放在中間」，看過後說「LADON 可以再大一點，然後下面放一個小的 YUE.」。裁切位置 `COVER_AT` 選在拱形背光的那條黑帶上，兩行字周圍至少 44 px 是暗的；`LADON` 超過約 50 px 會碰到亮邊，換圖或換位置要重找暗處。Behance 列表上的封面縮圖很小（官方寫 202×158），字在縮圖上幾乎看不出來，專案名稱是靠 Behance 自己顯示的標題。
- 字體 Archivo（SIL OFL），暖白色帶淡淡暗暈。名稱 `TITLE` 定義在 `make_frames.py`，兩組共用。
- 最後加鏡頭感：最亮高光的光暈、底片顆粒；不另外壓暗四角（背景本身就往四角變暗）。

### 尺寸（對照 Behance 的說明，2026-12-24 查）

| 項目 | Behance 的說明 | 這一組 |
| --- | --- | --- |
| 內頁寬度 | 專案頁以 1400 px 寬顯示，點開放大最多 2800 px；建議上傳 2800 px 以下 | 全部 2800 px 寬 |
| 內頁高度 | 沒有規定，圖依寬度往下排 | 3500（4:5）、1575（16:9）、2800（1:1） |
| 檔案大小 | 建議 10 MB 以下，超過 50 MB 不收 | 每張 1.2–3.3 MB，11 個檔共 25 MB |
| 格式 | JPEG、PNG | JPEG、RGB，沒有 EXIF |
| 封面 | 至少 808×632 | 2134×1669，同比例 |

- 直式 4:5 在 1400 px 寬顯示時是 1750 px 高，一般筆電螢幕一次看不完一張，要捲動；參考的專案也是這樣（直式多數是 1080×1350、1400×1750、1920×2400）。
- 808×632 出自 2020 年的說明頁，較新的頁面沒有再寫；上傳時用 Behance 的裁切工具確認。
- 出處：[Formatting Images For Display On Behance](https://help.behance.net/hc/en-us/articles/204484614-Guide-Formatting-Images-For-Display-On-Behance)、[Cover Images](https://help.behance.net/hc/en-us/articles/360033998134-Guide-Cover-Images)。

## 第一組（照 KHIONE，作者已退回）

照作者自己的 KHIONE 專案（`behance.net/gallery/187317559`）的結構做：10 張 16:9 渲染圖（4000×2250），黑底與陽光光束兩種場景，畫面上放 `“ 標籤 ”` 與細圓圈。檔案在 `renders/` 與 `frames/`，腳本是 `render_behance.py`、`render_all.sh`、`make_frames.py`。08 重渲過（拿掉 logo 與品名），其餘 01、04、05 的竿身上還看得到 TITAN。

### 第一組的圖

| 編號 | 檔案 | 內容 | KHIONE 對應 |
| --- | --- | --- | --- |
| 01 | `renders/01_cover.png` | 竿子斜躺在一道斜向陽光光束裡，鱗片鏤空的影子投在水泥地上 | 封面 |
| 02 | `renders/02_pattern.png` | 鱗片鏤空微距：暖光從背後穿過鱗片，打在金色內管上 | 微距花紋 |
| 03 | `renders/03_sunframe.png` | 低角度逆光、窄光束，握把兩端落在暗處，影子朝鏡頭 | 光束裡的零件 |
| 04 | `renders/04_lean.png` | 握把靠在石頭上（Poly Haven `rock_07`），冷色輪廓光 | 靠在石頭上 |
| 05 | `renders/05_pair.png` | 兩支竿斜放並排：祖母綠框＋金管、金框＋綠管 | 兩個瓶蓋 |
| 06 | `renders/06_exploded.png` | 兩支的握把零件沿軸向拉開 | 瓶蓋拔出 |
| 07 | `renders/07_band.png` | 前金環與鱗片框起點特寫，竿直立 | 瓶頸特寫 |
| 08 | `renders/08_print.png` | 沿竿身斜看，竿身印刷的編織與色帶（logo 與品名已拿掉，見「模型」） | 瓶身特寫 |
| 09 | `renders/09_butt.png` | 尾蓋與金色尾鈕（車削紋） | 瓶底 |
| 10 | `renders/10_final.png` | 兩支竿在黑色壓克力桌面上，從尾端看向握把 | Final Render |

各鏡頭的參數與取捨在 [HANDOFF.md](HANDOFF.md)；腳本是 `render_behance.py`，每個鏡頭一個 `shot_*` 函式。

## 模型

`model/naga180_v3_print.blend`：第三版多稜線外框、原始比例的握把，加上 D 款竿身印刷。這個檔不進 git，用 `tools/build_model.py` 一分鐘內重建（見下）。

- 作者 12-24 的決定：握把用 `NAGA/renders/naga_hero.png` 那版的比例（握把 129.55 mm），不用手寫標記的 171.35 mm 客製尺寸；竿身印刷用 D 款（NAGA 180＋TITAN）。
- 尺寸：竿身 Ø7.8（x 0–601.5）；前錐 600–628.1；鱗片外框 626.1–716.1（Ø18，圓周 5 片）；內管 Ø4；尾蓋 714.1–729.1；尾鈕到 729.55。1 BU = 1 mm，竿沿 +X，竿尖 x = 0。
- D 款印刷原本畫給 Ø5 的竿身，貼到 Ø7.8 上時：編織、線條、色帶蓋滿整圈，所以高度是原圖的 1.56 倍（長度不變）；logo 與品名維持畫的大小。只影響渲染圖，印刷用 PDF 沒動。
- 第二組全部（和第一組的 08）用的是不印 logo 與品名的同一個模型 `model/naga180_v3_plain.blend`：建模型時加 `--without logo_gold.png,name.png`，那兩張圖留在檔案裡但不混進印刷，編織、線條、色帶不變。第一組新舊 08 除了這兩塊以外逐像素幾乎相同（平均差 0.03/255）。
- 兩個來源檔 `NAGA/naga_shrimp_rod.blend` 與 `NAGA/archive_v2_ribbon_ribs/drawing_A3/naga_v2_custom_pD.blend` 只讀不存；`build_model.py` 拒絕覆寫它們。

## 重新渲染

需要 Blender 5.2 LTS、Python（numpy、Pillow）、ffmpeg（只有動畫要；不在 PATH 時設 `FFMPEG=/path/to/ffmpeg`，這台 Mac 的在 `~/Applications/ffmpeg/ffmpeg`）。Windows 用 Git Bash，在這個資料夾執行。Blender 不在預設路徑時，先設 `BLENDER=/path/to/blender`。有 NVIDIA 顯卡時用 OptiX，Apple silicon 用 Metal；都沒有就退回 CPU，會慢很多。

```bash
# 1. 下載素材（CC0，約 300 MB，不進 git）
python -I tools/fetch_assets.py assets/polyhaven     # 植物與石頭
python -I tools/fetch_realism.py assets              # 地面掃描、環境圖、表面瑕疵貼圖

# 2. 建模型（約一分鐘）
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --disable-autoexec \
    ../naga_shrimp_rod.blend --python tools/build_model.py -- \
    --print ../archive_v2_ribbon_ribs/drawing_A3/naga_v2_custom_pD.blend \
    --layout ../archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/layout_d.json \
    --save model/naga180_v3_print.blend
#    沒有 logo 與品名的模型（第二組用）：同一道指令加上  --without logo_gold.png,name.png  並存成 model/naga180_v3_plain.blend

# 3. 第二組：渲染 10 張與封面到 renders2/，再上字到 frames2/
bash render_set2.sh                # 全部 10 張（封面不用另外渲，從 04 裁）
bash render_set2.sh 01 06          # 只重出指定編號
python make_frames2.py --cover

# 第一組（已退回）：renders/ 與 frames/
bash render_all.sh                 # RTX 5070 Ti 上每張 0.4–1.8 分鐘；Apple M3 上 08 是 2.6 分鐘
MODEL=model/naga180_v3_plain.blend bash render_all.sh 08     # 08：沒有 logo 與品名的模型
python make_frames.py --cover
```

`render_set2.sh` 預設的 Blender 路徑是 macOS 的 `~/Applications/Blender.app`，`render_all.sh` 是 Windows 的；都可以用 `BLENDER=` 換。第二組只需要步驟 1 的 `fetch_realism.py`（表面瑕疵貼圖），不需要植物與石頭。

macOS：`BLENDER=~/Applications/Blender.app/Contents/MacOS/Blender`；系統的 Python 沒有 numpy 與 Pillow，用裝了這兩個套件的 Python 執行 `make_frames.py` 與 `tools/*.py`。

調一個鏡頭時：

```bash
bash tools/pv2.sh hero                                   # 第二組：30% 尺寸的預覽，存到 preview/l_hero.png
PVNAME=a bash tools/pv2.sh cage --yaw 30 --warm 1.4      # 帶參數、換檔名（preview/l_a.png）
python make_frames2.py --draft --cover                   # 用預覽圖試排字，存到 preview/f_*.jpg
bash tools/pv.sh cover                                   # 第一組：1280×720 預覽，幾秒，存到 preview/
PVNAME=a bash tools/pv.sh sweep --t 0.58 --bar 0.8       # 帶參數、換檔名
bash tools/rr.sh lean rock 0.30,0.20,0.62,0.70           # 只渲一塊，4000 px 原尺寸，看 100% 材質
python tools/view.py renders/04_lean.png out.jpg --width 1800                  # 縮小看全圖
python tools/view.py renders/04_lean.png out.jpg --crop 1500,600,3000,1500     # 裁 100% 局部
python tools/view.py renders/01_cover.png out.jpg --grid --width 1800          # 疊格線，讀標籤位置
python tools/sheet.py sheet.jpg 2 960 preview/a.png preview/b.png              # 並排比較
```

`render_behance.py` 開頭的註解列出全部選項（`--preview`、`--region`、`--t`、`--cam`、`--lens`、`--spin`……）。每個鏡頭還讀自己的幾個數字（`--warm`、`--rim`、`--front`……），預設值就是交付的那張。

## 第一組畫面上的字

字與位置寫在 `make_frames.py` 開頭的 `FRAMES`，位置是畫面比例（左上為原點），指項目的中心。改完執行 `python make_frames.py --cover`，幾秒鐘，不用重新渲染。

- 版面照 KHIONE 的 10 張原圖量的（`uvx gallery-dl` 抓得到）：
  - 標籤 `“ Text ”`：寬體 ExtraBold，大寫字高約 30 px，沒有引線，放在產品旁邊的黑處；KHIONE 固定在 x 0.15 或 0.85、高度約一半。
  - 細圓圈：標在被指的零件上、靠標籤那一側的邊緣，和標籤在同一條水平線上。看得到整個零件的圖（05、06）直徑 29 px，特寫（07–09）63 px，線寬 4 px。
  - 底部中央小字（05、06、10）；封面上方中央是專案名稱、左右各一個標籤、底部中央是署名。
- 這裡的竿子在 05、06、08 是斜的，標籤沒辦法像 KHIONE 放左右兩側，改放在「從零件拉一條水平線會碰到的黑處」：05、06 在每個鱗片框起點的左邊，08 在編織下方的右邊。圓圈位置是用輪廓量出來的（第一片鱗片的頂緣）。
- 顏色：KHIONE 全部是白的。這裡也是白字帶淡淡暗暈，只有後面整片都亮到白色反而不清楚時才改用近黑（`LIGHT_GROUND`）：目前只有 09 尾鈕上的圓圈。陽光地面的亮度是 0.37，上面的字維持白色。
- 封面標題 `TITLE = "LADON"`：希臘神話裡盤在樹上守金蘋果的龍，對應綠色鱗片框包著金色內管；和 KHIONE 一樣是希臘神話的名字。這是 Claude 取的，作者還沒確認；改名只要改 `TITLE` 再跑一次。新名字沒有現成的字樣，用和標籤同一套 Archivo（較細、字距拉開）排。
- 封面右側的 `“ SHRIMP ROD ”`：KHIONE 這個位置放製作時間（`“ 1 MONTH ”`），這裡沒有可查證的數字，先放品類。
- 字體 Archivo（寬體，SIL OFL，檔案在 `assets/fonts/`），不是 KHIONE 原本的字體。
- 最後一步加鏡頭感：最亮高光的光暈、四角略暗、底片顆粒。

## 動畫

### 第二組的動畫（作者選的五段已渲完，12-25）

作者 12-24 深夜說「可以開始做了」，隨後補一句「你也可以先給我分鏡跟腳本，不用直接渲染」。看了第一版分鏡（燈不動、只有竿子轉）後說「感覺可以多一點光影變化＋近鏡頭特點放大」，接著「各段都短短的即可，然後各段各別都可以做成 gif」。第二版照這三句改：燈會動、多了近鏡頭、每段 3 秒、各自一個 GIF。

**12-25 他看完第二版回「D E不需要 其他可以渲染了」**：渲 A、B、C、F、G 五段，D（`button`）與 E（`axis`）不做。這兩段的鏡頭還留在 `render_set2.py` 與 `render_anim2.sh` 的 `CLIPS` 裡，指名才會渲。

**12-25 早上他看了 G 的成品說「Ｇ在爆炸的時候整個可以旋轉」**：G 改成開合的同時整支繞軸轉。轉 144° 而不是其他段的 72°，是我定的：爆炸圖裡握把小，轉慢了看不出來（`--turn` 可調，要是 72 的倍數才接得上）。原本只渲前半、後半倒著播（`mirror`）；轉起來以後倒著播會變成轉回去，所以改成 72 格全渲。不轉的舊版在 `preview/ladon_exploded_v1_noturn.gif`。

- 分鏡表：`preview/storyboard_anim_v2.jpg`（用小尺寸預覽畫面拼的，不進 git）。第一版 `preview/storyboard_anim.jpg` 已被取代。
- 動態草稿：`preview/animatic_v2_A_scales.gif` … `animatic_v2_G_exploded.gif`（400–480 px 寬、3 秒，只看動作與燈的走法，不是正式畫質）。

每段各自獨立循環，都是 72 格、每秒 24 格、3 秒（畫面 1200×1500；D、E 是 1200×1200）。「每格」「整段」是 12-25 在這台 Mac（M3、Metal、320 取樣、噪點門檻 0.015）整段渲的實測；D、E 沒渲，是 12-24 各渲一格量的。

| 段 | 鏡頭 | 鏡位 | 竿子 | 燈 | 畫面 | 每格 | 整段 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | `scales` | 04 鱗片微距（封面那個畫面） | 繞軸轉 72° | 兩盞冷色燈繞著竿身左右擺一次（±28°），亮線在拱邊遊走；橘色背光不動，只有強弱 ±30% | 1200×1500 | 67 秒 | 81 分鐘 |
| B | `ridge` | 新鏡位：比 04 再近一倍，一片鱗的稜線 | 不動 | 場燈壓到 35%，一條細光條從左繞到右（−80° 到 +80°），兩端淡入淡出 | 1200×1500 | 87 秒 | 105 分鐘 |
| C | `band` | 08 的鏡位拉近 1.45 倍：金環與黑錐頭 | 不動 | 08 那條條燈繞著竿身走（−75° 到 +165°），高光線橫越黑錐頭、金環、鱗片，兩端淡入淡出 | 1200×1500 | 32 秒 | 39 分鐘 |
| D | `button` | 新鏡位：09 拉近 1.9 倍，尾蓋金面 | 繞軸轉 72°（後方鱗片在動） | 金面對應的柔光箱縮小一半、繞鏡面反射方向一圈，車削紋的扇形反光跟著轉；蓋身的冷色燈左右擺 ±30° | 1200×1200 | 20 秒（一格） | 沒渲，估 24 分鐘 |
| E | `axis` | 06 順軸心往裡看 | 外框繞軸轉 72° | 三盞燈反方向繞軸一圈，亮面沿隧道口轉 | 1200×1200 | 64 秒（一格） | 沒渲，估 76 分鐘 |
| F | `hero` | 01 的構圖拉近（鏡頭距離 500 → 400） | 繞軸轉 72° | 冷色燈與補光壓到 30%、橘色背光不變，一道窄光帶從前金環滑到後金環（只照鱗片外框、內管與金環；不照竿身，也不照黑錐頭與黑尾蓋） | 1200×1500 | 15 秒 | 18 分鐘 |
| G（加選） | `exploded` | 07 爆炸圖 | 合體 → 零件同時沿軸滑開 → 全開停一下 → 原路合回去；同時整支繞軸轉 144°（兩片鱗的間距） | 不動 | 1200×1500 | 10 秒 | 13 分鐘 |

- 五段合計 4 小時 9 分（G → F → C → A → B，00:17 到 04:24，中間插了幾次小圖測試）；F 改了光帶後又重渲一次 18 分鐘，G 加了旋轉後重渲一次 13 分鐘（72 格全渲；第一次是 37 格 6 分鐘）。12-24 用單格估的是 5 小時 10 分；整段實測的每格時間都比當時量的單格短（A 81 → 67 秒，B 111 → 87，C 40 → 32），原因沒查。
- 燈的動法寫在 `render_set2.py` 的「light moves」：`swing`（擺過去再擺回來）、`orbit`（繞一圈）、`gate`（淡入淡出）、`bar`（細光條）。它們只在渲動畫（`--frames`）時生效，靜態圖的燈、鏡位都沒變；`ridge` 與 `button` 是為動畫加的鏡頭。
- 為什麼 A 的橘光不跟著擺：擺到正面會把祖母綠染成橄欖色（試過 ±30°）。
- 為什麼 F 的光帶不照黑色零件：12-25 第一次整段渲出來，光帶經過黑錐頭與黑尾蓋時，亮面黑會整片變成平的灰色，像換了材質（各約 8 格）。試過把黑色零件的光帶降到 12%（`--bardark 0.12`）還是灰，所以預設不照（`--bardark 0`），黑色零件只留場燈的反光；光帶的行程也從 ±100 縮到 ±80 mm（`--run`），讓它多數時間落在鱗片上。分鏡草稿上這個灰塊就在，當時我沒看出來。
- 首尾接縫用小尺寸草稿量過：每段「最後一格到第一格」的平均差和「第一格到第二格」差不多（A 18.0／19.1，B 3.6／2.1，C 1.7／0.7，D 3.3／3.2，E 7.8／7.4，F 1.4／1.4，滿分 255）。
- 還沒做、作者可能會要調的：光條的亮度與寬度、擺動幅度、B 和 C 回到暗場時留多少底光。都有命令列參數（`--bar`、`--barw`、`--swing`、`--low`、`--a0`、`--a1`），用 `--frames 8` 出八格小圖就能看。

```bash
bash render_anim2.sh               # 作者選的五段（CHOSEN），短的先渲：exploded、hero、band、scales、ridge，約四小時一刻
bash render_anim2.sh scales band   # 只渲指定的段（exploded | hero | band | scales | ridge | button | axis）
```

格子進 `anim2/<鏡頭>/`（不進 git），成品進 `gif2/`。已渲好的格子不會重渲，中斷後再跑會接著渲（只重新轉檔也是跑同一行，幾十秒）；要重做（例如改了燈的參數）就先刪掉 `anim2/<鏡頭>/`。轉檔時 `make_gif.py --bloom 0.12` 先替每格加上和靜態圖一樣的高光光暈（不加顆粒，GIF 會變大）。

五段 GIF 與 MP4 都不放字（作者 12-25：「gif可以幫我刪除字」）。`make_gif.py --name` 可以壓名稱，目前沒有任何一段使用。

成品（`gif2/`，12-25）。每個 GIF 都是 3 秒、無限循環；MP4 都是 1200×1500、每秒 24 格、3 秒：

| 段 | GIF | 尺寸 | 每秒 | 大小 | MP4 |
| --- | --- | --- | --- | --- | --- |
| A | `ladon_scales.gif` | 640×800 | 12 格 | 9.9 MB | `ladon_scales.mp4` 5.8 MB |
| A（順暢版） | `ladon_scales_24fps.gif` | 640×800 | 24 格 | 19.5 MB | 同上 |
| B | `ladon_ridge.gif` | 640×800 | 12 格 | 9.3 MB | `ladon_ridge.mp4` 3.3 MB |
| B（順暢版） | `ladon_ridge_24fps.gif` | 640×800 | 24 格 | 17.5 MB | 同上 |
| C | `ladon_band.gif` | 640×800 | 24 格 | 9.4 MB | `ladon_band.mp4` 2.1 MB |
| F | `ladon_hero.gif` | 720×900 | 24 格 | 8.9 MB | `ladon_hero.mp4` 2.1 MB |
| G | `ladon_exploded.gif` | 800×1000 | 24 格 | 9.3 MB | `ladon_exploded.mp4` 1.4 MB |

- GIF 的寬度與格率是照「每個都壓在 Behance 建議的 10 MB 內」定的，寫在 `render_anim2.sh` 的 `CLIPS`。大小單位是 10⁶ byte。
- A、B 整個畫面都在動，640×800、24 格是 17–20 MB。換抖色（bayer、不抖色）或減到 128 色都還有 14–18 MB，24 格要進 10 MB 得縮到寬 440 左右，所以這兩段的小檔版隔格取（`make_gif.py --gif-fps 12`），另外留一個 24 格的順暢版給作者挑：Behance 收到 50 MB，只是載入慢。
- F 在 800 寬是 10.9 MB，縮到 720 寬 8.9 MB。
- 每個 GIF 都抽關鍵格看過，並量了首尾接縫（最後一格到第一格／第一格到第二格的平均差，滿分 255）：A 11.8／12.0（12 格版 18.3／19.4），B 2.1／1.8（12 格版 4.2／3.0），C 1.0／0.7，F 1.2／1.1。G 0.7／0.6。
- F 的第一版（光帶把黑錐頭、黑尾蓋照成灰色的那版）留在 `preview/ladon_hero_v1_greyband.gif` 與 `.mp4` 供比較，格子刪了；要重現：`--bardark 1 --run 100`。

五段剪成一支（12-25 晚上，作者：「這五部剪在一起 中間也可以放產品名稱」）：`gif2/ladon_film.mp4`，1200×1500、每秒 24 格、18.3 秒、24 MB、沒有聲音，也複製到 `~/Desktop/LADON 動畫/MP4/`。`python make_film.py` 重做（幾分鐘內）；它讀 `anim2/` 的原始格子，不是把五個 MP4 再壓一次。

- 第一版把名稱放在第三、四段之間，段與段只有 10 格的疊化。作者看了指著名稱那一拍說「這個可以放在最後 然後鏡頭跟鏡頭之間可以做一點轉場」。現在是第二版。
- 順序：A 鱗片 → B 稜線 → C 金環 → G 爆炸圖 → F 主視覺 → 名稱。主視覺排最後是為了讓名稱接在它後面（名稱壓在同一個鏡頭上）；順序是 Claude 排的，改開頭的 `ORDER`。
- 每段完整播一輪（3 秒）。段與段之間的轉場 20 格：畫面先失焦、在最糊的時候換鏡頭、再對回焦；轉場時兩段各自沿著循環多走幾格，所以沒有哪一格被吃掉。開頭從黑、從失焦進來。
- 片尾名稱 3.3 秒：F 主視覺播完後原鏡頭失焦、壓暗，正中央 `LADON`、下面小的 `YUE.`（和封面同一套字，比例是封面的 1.7 倍，1200 px 寬的畫面上大寫字高約 30 px），最後收黑。沒有另外做黑底字卡。
- `--no-name` 出不放名稱的版本（15 秒）；`--sheet 檔名.jpg` 只出每半秒一格的分鏡小圖，幾秒鐘，改順序或時間先看這個。

Behance 對動畫的規定（2026-12-24 查）：

- GIF 只能放在專案內容裡，不能當封面；建議 10 MB 以下，超過 50 MB 不收（[Project Image Suggestions](https://help.behance.net/hc/en-us/articles/204484614)，這是對一般圖片寫的，沒有另外寫 GIF 的上限）。
- GIF 要在上傳前就設成循環（[FAQ](https://help.behance.net/hc/en-us/articles/115004491127-FAQ-How-do-I-set-my-GIF-to-play-on-loop)）；`make_gif.py` 寫的是無限循環。
- 直接上傳的影片：Adobe 社群論壇的回覆說最寬 1280 px、最大 1 GB，沒有自動播放或循環的設定。這幾點沒有在 Behance 說明頁上查到原文，上傳前要再確認。

### 第一組的四段（沒渲，不配第二組）

下面四段是照第一組的場景寫的（陽光、石頭地面、黑桌），用的是有 logo 的 `model/naga180_v3_print.blend`，`render_anim.sh` 的 Blender 路徑是 Windows 的。

`bash render_anim.sh` 渲四段，各自首尾相接成循環，1600×900，再用 `make_gif.py` 轉成 GIF（1280 寬）與 MP4：

| 鏡頭 | 輸出 | 格數 | 內容 |
| --- | --- | --- | --- |
| `pattern` | `gif/naga180_scale_macro` | 72 | 鱗片微距，竿身繞軸轉 72°（圓周 5 片，轉 72° 回到同一畫面，所以無縫） |
| `spin` | `gif/naga180_scale_shadow` | 72 | 陽光下握把自轉 72°，地面影子跟著流動 |
| `sweep` | `gif/naga180_light_sweep` | 72 | 黑桌上兩支竿，一條冷色條燈從竿身掃到尾端，兩頭淡入淡出 |
| `cover` | `gif/naga180_sun_sweep` | 96 | 封面場景，光束掃過握把 |

已渲好的格子不會重渲，要重做就刪掉 `anim/<鏡頭>/`。`sweep` 的條燈預設（`--bar 0.8 --spread 22`）只在 t = 0.30、0.58、0.76 看過預覽；再強會把祖母綠洗成薄荷色。

## 場景怎麼搭

- 陽光光束：一盞太陽燈加一片開了長縫的黑色遮板（只擋陰影光線，鏡頭與反射看不到它）。光束的位置、寬度寫在各鏡頭的 `bands`。
- 鱗片影子：外框是鏤空的，內管只有 Ø4，陽光穿過兩層鏤空投到地面。握把轉 36° 影子就從「鱗片形」變成「小三角形」。
- 竿子專用的燈：用 light linking 只照竿子，所以地面與黑色桌面上不會出現燈的反光。
- 05、06、10 的金框綠管是模型檔裡原本就有的第二個配色（Rod B），不是新設計。

## 寫實材質（`realism.py`）

顏色沿用模型檔，只改表面：

| 零件 | 做法 |
| --- | --- |
| 鱗片外框（綠色陽極） | 噴砂霧面：0.1 mm 顆粒加 0.6 mm 斑駁、氧化層的柔光、稜線染色較薄所以偏亮 |
| 金環、尾鈕、內管 | 車削紋：繞軸的細環紋、高光沿軸向拉長（anisotropic），端面是同心圓紋 |
| 前錐、尾蓋（黑） | 霧面黑漆：柔和高光、輕微橘皮、極少量灰塵 |
| 竿身印刷 | 透明漆有輕微起伏與不均勻的光澤，不是鏡面 |
| 黑色桌面（10、sweep） | 有擦痕與灰塵的黑色壓克力（`dark_floor`） |
| 陽光下的地面 | Poly Haven 實物掃描，adaptive subdivision 做真實起伏，兩份錯位混合所以看不到重複 |

金屬反射的是一張攝影棚環境圖，只給反射光線看，不影響陽光與影子。

## 素材來源與授權

- 植物、石頭：Poly Haven（`shrub_04` 用在 01、`rock_07` 用在 04；`rock_09`、`moon_rock_02`、`shrub_03`、`fern_02`、`nettle_plant` 也會下載，交付的圖沒用到），CC0，可商用、不必標示。
- 地面掃描與環境圖：Poly Haven（`moon_flat_macro_01`、`moon_dusted_01`、`brown_photostudio_02`），CC0。
- 表面瑕疵貼圖：ambientCG（`SurfaceImperfections014`、`SurfaceImperfections020`、`Scratches001`、`Scratches004`、`Fingerprints003`），CC0。
- 字體：Archivo，SIL Open Font License 1.1（授權檔在 `assets/fonts/OFL.txt`）。
- `reference/`：別人的 Behance 作品，只當參考，不可上傳，不進 git（`.gitignore` 排除）。第二組參考的專案只在暫存資料夾看過，沒有留在這裡。
