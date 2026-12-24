# NAGA 180 — Behance 專案素材

照作者自己的 KHIONE 專案（`behance.net/gallery/187317559`）的結構做：10 張 16:9 渲染圖（4000×2250），黑底與陽光光束兩種場景，畫面上只放小標籤。圖由作者自己上傳 Behance，這個資料夾只產出素材。

換電腦或接手，先讀 [HANDOFF.md](HANDOFF.md)：現況、待辦、打光與材質的經驗。

## 現況（2026-12-24）

| 項目 | 狀態 |
| --- | --- |
| 10 張靜態圖 `renders/NN_*.png`（無字原圖） | 完成。每張看過縮小全圖，並抽查 100% 局部 |
| 標籤版 `frames/`、Behance 封面 2134×1669 | **未完成**：`make_frames.py` 的標籤位置還是舊構圖的，要重排 |
| 光影動畫（GIF＋MP4） | **未渲染**：作者 12-24 說先不用。鏡頭與指令備好，見「動畫」 |

## 圖

作者認可的標準是 [approved/standard_pattern_macro.png](approved/standard_pattern_macro.png)（鱗片鏤空微距）。每張都以它的氛圍為準：黑底、深祖母綠有顆粒、暖橘光從背後穿過鱗片、冷色輪廓光、幾乎沒有正面補光。

| 編號 | 檔案 | 內容 | KHIONE 對應 |
| --- | --- | --- | --- |
| 01 | `renders/01_cover.png` | 竿子斜躺在一道斜向陽光光束裡，鱗片鏤空的影子投在水泥地上 | 封面 |
| 02 | `renders/02_pattern.png` | 鱗片鏤空微距：暖光從背後穿過鱗片，打在金色內管上 | 微距花紋 |
| 03 | `renders/03_sunframe.png` | 低角度逆光、窄光束，握把兩端落在暗處，影子朝鏡頭 | 光束裡的零件 |
| 04 | `renders/04_lean.png` | 握把靠在石頭上（Poly Haven `rock_07`），冷色輪廓光 | 靠在石頭上 |
| 05 | `renders/05_pair.png` | 兩支竿斜放並排：祖母綠框＋金管、金框＋綠管 | 兩個瓶蓋 |
| 06 | `renders/06_exploded.png` | 兩支的握把零件沿軸向拉開 | 瓶蓋拔出 |
| 07 | `renders/07_band.png` | 前金環與鱗片框起點特寫，竿直立 | 瓶頸特寫 |
| 08 | `renders/08_print.png` | 沿竿身斜看，竿身印刷：NAGA 180、編織、TITAN | 瓶身特寫 |
| 09 | `renders/09_butt.png` | 尾蓋與金色尾鈕（車削紋） | 瓶底 |
| 10 | `renders/10_final.png` | 兩支竿在黑色壓克力桌面上，從尾端看向握把 | Final Render |

各鏡頭的參數與取捨在 [HANDOFF.md](HANDOFF.md)；腳本是 `render_behance.py`，每個鏡頭一個 `shot_*` 函式。

## 模型

`model/naga180_v3_print.blend`：第三版多稜線外框、原始比例的握把，加上 D 款竿身印刷。這個檔不進 git，用 `tools/build_model.py` 一分鐘內重建（見下）。

- 作者 12-24 的決定：握把用 `NAGA/renders/naga_hero.png` 那版的比例（握把 129.55 mm），不用手寫標記的 171.35 mm 客製尺寸；竿身印刷用 D 款（NAGA 180＋TITAN）。
- 尺寸：竿身 Ø7.8（x 0–601.5）；前錐 600–628.1；鱗片外框 626.1–716.1（Ø18，圓周 5 片）；內管 Ø4；尾蓋 714.1–729.1；尾鈕到 729.55。1 BU = 1 mm，竿沿 +X，竿尖 x = 0。
- D 款印刷原本畫給 Ø5 的竿身，貼到 Ø7.8 上時：編織、線條、色帶蓋滿整圈，所以高度是原圖的 1.56 倍（長度不變）；logo 與品名維持畫的大小。只影響渲染圖，印刷用 PDF 沒動。
- 兩個來源檔 `NAGA/naga_shrimp_rod.blend` 與 `NAGA/archive_v2_ribbon_ribs/drawing_A3/naga_v2_custom_pD.blend` 只讀不存；`build_model.py` 拒絕覆寫它們。

## 重新渲染

需要 Blender 5.2 LTS、Python（numpy、Pillow）、ffmpeg（只有動畫要）。Windows 用 Git Bash，在這個資料夾執行。Blender 不在預設路徑時，先設 `BLENDER=/path/to/blender`。有 NVIDIA 顯卡時用 OptiX；沒有就退回 CPU，會慢很多。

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

# 3. 渲染 10 張（RTX 5070 Ti 上每張 0.4–1.8 分鐘）
bash render_all.sh                 # 全部
bash render_all.sh 03 08           # 只重出指定編號

# 4. 加標籤、顆粒，出 frames/ 與封面（標籤位置待重排，見 HANDOFF.md）
python make_frames.py --cover
```

調一個鏡頭時：

```bash
bash tools/pv.sh cover                                   # 1280×720 預覽，幾秒，存到 preview/
PVNAME=a bash tools/pv.sh sweep --t 0.58 --bar 0.8       # 帶參數、換檔名
bash tools/rr.sh lean rock 0.30,0.20,0.62,0.70           # 只渲一塊，4000 px 原尺寸，看 100% 材質
python tools/view.py renders/04_lean.png out.jpg --width 1800                  # 縮小看全圖
python tools/view.py renders/04_lean.png out.jpg --crop 1500,600,3000,1500     # 裁 100% 局部
python tools/view.py renders/01_cover.png out.jpg --grid --width 1800          # 疊格線，讀標籤位置
python tools/sheet.py sheet.jpg 2 960 preview/a.png preview/b.png              # 並排比較
```

`render_behance.py` 開頭的註解列出全部選項（`--preview`、`--region`、`--t`、`--cam`、`--lens`、`--spin`……）。每個鏡頭還讀自己的幾個數字（`--warm`、`--rim`、`--front`……），預設值就是交付的那張。

## 畫面上的字

字與位置寫在 `make_frames.py` 開頭的 `FRAMES`，位置是畫面比例（左上為原點），指項目的中心。改完執行 `python make_frames.py --cover`，幾秒鐘，不用重新渲染。

- 版面照 KHIONE 量的：標籤 `“ Text ”`（寬體 ExtraBold，大寫字高約 30 px）、細圓圈標在被指的零件上、底部中央小字、封面上方品名、封面左右各一個標籤。
- 每個項目依它後面的畫面亮度選色：暗處用白字（帶淡淡暗暈），亮處（陽光地面）用近黑字。
- 封面標題用竿身上印的「NAGA 180」字（`patterns/layout_d/name.png`）。
- 封面右側的 `“ SHRIMP ROD ”`：KHIONE 這個位置放製作時間（`“ 1 MONTH ”`），這裡沒有可查證的數字，先放品類。
- 字體 Archivo（寬體，SIL OFL，檔案在 `assets/fonts/`），不是 KHIONE 原本的字體。
- 最後一步加鏡頭感：最亮高光的光暈、四角略暗、底片顆粒。

## 動畫（未渲染）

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
- `reference/`：別人的 Behance 作品，只當參考，不可上傳，不進 git（`.gitignore` 排除）。
