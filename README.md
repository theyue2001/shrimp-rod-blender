# shrimp-rod-blender

用 Blender Python 腳本產生的蝦竿參數化模型，包含兩款鏤空握把設計，附產品渲染圖、幾何驗證報告與 A3 工程圖。NAGA 款另有竿身圖案的印刷稿與包裝紙卡刀模。

<p align="center">
  <img src="NAGA/renders/naga_colourways.png" width="49%" alt="NAGA 鱗片鏤空款握把（第三版多稜線外框），兩種配色">
  <img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/naga_v2_custom_variants.png" width="49%" alt="NAGA 鱗片鏤空款握把（客製尺寸版，第二版外框），兩種配色">
</p>

## 專案簡介

這是蝦竿握把的外觀開發專案。流程是依參考圖或設計概念圖重建 3D 模型，再用參數調整花紋密度、鏤空結構與尺寸。產出的渲染圖給需求方確認外觀，A3 工程圖給工廠打樣時參考，竿身圖案另出可列印的印刷稿。

目前有兩款設計。

### NAGA 鱗片鏤空款（第二版、第三版外框並存，版本待選定）

祖母綠的蛇鱗狀鏤空外框包住金色內管，兩端是黑色與金色的端件。外框由腳本直接產生網格，沒有用布林運算，每條肋都有多道稜線。

外框做過三版。第三版（多稜線）是目前的主檔，第二版（立體肋）保存在 `NAGA/archive_v2_ribbon_ribs/`，兩版還沒決定要用哪一版。

**第三版（多稜線外框，目前的主檔）**

<p align="center">
  <img src="NAGA/renders/naga_hero.png" width="98%" alt="NAGA 握把主視覺（第三版多稜線）">
</p>

<p align="center">
  <img src="NAGA/renders/naga_scale_detail.png" width="49%" alt="鱗片外框特寫（第三版多稜線）">
  <img src="NAGA/renders/naga_v2_v3_compare.png" width="49%" alt="第二版與第三版（多稜線）外框比較">
</p>

**客製尺寸版（第二版外框，品名 NAGA 180）**

最新的客製尺寸版在 [`NAGA/archive_v2_ribbon_ribs/drawing_A3/`](NAGA/archive_v2_ribbon_ribs/drawing_A3/)。它依需求方在圖上手寫標記的尺寸重建：握把段 171.35 mm，前箍 Ø6、前錐 40、外框長 90（中央 Ø19、兩端 Ø16），Ø4 金色內管從握把最前端貫穿到外框尾端。

<p align="center">
  <a href="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/naga_v2_custom_pD_hero.png"><img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/web/naga_v2_custom_pD_hero.jpg" width="98%" alt="NAGA 客製尺寸版握把主視覺"></a>
</p>

握把前面的細長竿身印上 D 款圖案：深綠底配金色編織與金線。從握把往竿尖依序是金色 TITAN logo、短編織、品名 NAGA 180、長編織，三個接頭各有一段編織。D 款是需求方從四款提案裡選的。品名 NAGA 180 是需求方指定的，logo 依需求方的要求改成配合整體配色的金色。

<p align="center">
  <a href="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/naga_v2_custom_pD_rod.png"><img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/web/naga_v2_custom_pD_rod.jpg" width="98%" alt="握把與竿身尾節的 D 款圖案"></a>
</p>

<p align="center">
  <a href="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/naga_v2_custom_pD_logo.png"><img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/web/naga_v2_custom_pD_logo.jpg" width="98%" alt="竿身上的 TITAN logo 與品名 NAGA 180"></a>
</p>

上面三張是縮小版，點圖可開原尺寸渲染圖（每張 16–25 MB）。

- **模型檔**：圖案已經貼進 `naga_v2_custom_pD.blend`，用 Blender 打開就看得到。`naga_v2_custom.blend` 是沒有圖案的版本。
- **印刷稿**：同一份排版另出兩張 PDF。
  - [側視圖（A3）](NAGA/archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/NAGA180竿身圖案_D款.pdf)：各段位置與長度、logo 與品名的大小、色票。
  - [展開圖（A4，1:1）](NAGA/archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/NAGA180竿身圖案_D款_展開圖1比1.pdf)：把繞竿一圈的圖案攤平，照實際大小列印。
- **較早的試貼**：第 01 款（黑底綠緞帶與金線）的渲染圖仍在同一個資料夾的 `renders/`，檔名含 `p01`。

貼法、打光、排版的決定與待確認項目見 [工程圖資料夾的 README](NAGA/archive_v2_ribbon_ribs/drawing_A3/README.md)。

<p align="center">
  <img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/NAGA180竿身圖案_D款_preview.png" width="49%" alt="NAGA 180 竿身圖案 D 款，側視圖印刷稿">
  <img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/NAGA180竿身圖案_D款_展開圖1比1_preview.png" width="49%" alt="NAGA 180 竿身圖案 D 款，1:1 展開圖">
</p>

客製尺寸版握把段的 A3 工程圖（主視圖、轉 90° 視圖、剖面 B–B、立體圖）。這張圖只畫握把，不含竿身與圖案：

<p align="center">
  <img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/NAGA蝦竿握把_v2_A3_preview.png" width="80%" alt="NAGA 客製尺寸版握把 A3 工程圖">
</p>

<p align="center">
  <img src="NAGA/archive_v2_ribbon_ribs/drawing_A3/renders/naga_v2_custom_detail.png" width="60%" alt="鱗片外框特寫（客製尺寸版）">
</p>

**包裝紙卡**

NAGA 蝦竿的包裝紙卡刀模在 [`NAGA/packaging/`](NAGA/packaging/)，整張 50 × 13.38 cm、中間條寬 6.5 cm。有兩版：依需求方的原檔改尺寸的第一版，以及深綠底、金邊鱗片的第二版視覺（下圖）。

<p align="center">
  <img src="NAGA/packaging/NAGA蝦竿包裝_新視覺_高50_preview.png" width="30%" alt="NAGA 蝦竿包裝紙卡第二版視覺，高 50 cm、中間 6.5 cm">
</p>

### 花紋鏤空款（定案：4／3 交錯排列，較早的設計）

祖母綠陽極金屬握把，裝飾管上有貫穿的六瓣花孔，從孔可以看到內層的金色襯管。需求方回饋原圖太密（7.6 cm 內每一直排有 6–7 朵花），要求減半，最後定案為 4 朵與 3 朵交錯排列，共 21 朵。

這款不再在首頁展示渲染圖。渲染圖仍在 [`renders/`](renders/)，123 mm 握把的 A3 工程圖在 [`drawing_A3/`](drawing_A3/)，技術說明見 [docs/floral_rod.md](docs/floral_rod.md)。

## 核心功能

- **改參數重建整支竿**：尺寸、花數、鱗片數都集中在腳本開頭的 `PARAMS`。改值後重跑，模型、材質、燈光與相機會一起重建。
- **多版本並存**：
  - 花紋款可產生三種排列：A 每排 4 朵、B 每排 3 朵、C 4／3 交錯。
  - NAGA 款可產生兩種配色：綠框金管、金框綠管。舊版外框可用 preset 重建。
- **產品渲染**：內建攝影棚燈光與多個相機（全竿、握把、特寫、比較圖），用 Cycles 輸出。
- **幾何驗證**：自動檢查以下項目，結果輸出成 JSON 報告：
  - 外徑、壁厚、長度
  - 貫穿孔數（由拓撲計算）
  - 非流形邊與退化面
- **A3 工程圖**：從模型網格擷取三視圖與剖面線稿，排成 A3 PDF，內容包含尺寸標註與標題欄。
- **竿身圖案與印刷稿**（NAGA 客製尺寸版）：圖案依排版檔貼到竿身上渲染，也可以存成貼好圖案的模型檔。同一份排版另出側視圖（A3）與 1:1 展開圖（A4）兩張 PDF。

## 主要元件

| 元件 | 主要責任 |
| --- | --- |
| [`shrimp_rod_generator.py`](shrimp_rod_generator.py) | 花紋款產生器：竿身、錐段、花紋管（布林切孔）、尾端、材質、攝影棚、驗證、渲染 |
| [`drawing_A3/`](drawing_A3/) | 花紋款 123 mm 握把版模型與 A3 工程圖的產生流程 |
| [`NAGA/naga_rod_generator.py`](NAGA/naga_rod_generator.py) | NAGA 款產生器：鱗片外框網格、內管、端件、竿身與 NAGA 標誌、驗證、渲染 |
| [`NAGA/drawing_A3/`](NAGA/drawing_A3/) | NAGA 握把 A3 工程圖的產生流程 |
| [`NAGA/archive_v2_ribbon_ribs/drawing_A3/`](NAGA/archive_v2_ribbon_ribs/drawing_A3/) | NAGA 客製尺寸版（第二版外框）：模型（含貼好 D 款圖案的版本）、A3 工程圖、渲染腳本與渲染圖、竿身圖案（提案、D 款排版、印刷稿、設計稿 PDF） |
| [`NAGA/packaging/`](NAGA/packaging/) | NAGA 蝦竿包裝紙卡刀模（高 50 cm、中間 6.5 cm）：改尺寸的第一版與第二版視覺、產生腳本與預覽 |
| [`NAGA/behance/`](NAGA/behance/) | NAGA 180 的 Behance 專案素材：10 張渲染圖（4000×2250）、各鏡頭的打光與材質腳本、標籤排版、動畫腳本、交接筆記 |
| [`PRISM/packaging/`](PRISM/packaging/) | PRISM 釣線的圓形包裝標、規格貼紙與吊卡：把點陣原稿（PNG、PDF 裡的圖）轉成 `.ai`／PDF 的腳本、成品與預覽 |
| [`validation/`](validation/)、[`NAGA/validation/`](NAGA/validation/) | 幾何驗證報告 |

## 開發需求

| 類別 | 需求 | 說明 |
| --- | --- | --- |
| 建模軟體 | Blender 5.2 LTS（測試版本 5.2.1） | 產生器與工程圖擷取腳本都在 Blender 內執行（bpy） |
| Python 套件 | reportlab、Pillow、numpy、PyMuPDF、fontTools | 排 PDF 與處理圖案的腳本需要，在一般 Python 環境執行，不在 Blender 內。工程圖 `layout_a3.py` 只要 reportlab 與 Pillow；竿身圖案的腳本另外要 numpy。PyMuPDF 在這些腳本只用來輸出預覽圖，包裝刀模的腳本則必須有；包裝第二版視覺的腳本還要 fontTools |
| 字型 | Times New Roman Italic | NAGA 標誌文字。`LOGO_FONT` 預設為 `C:\Windows\Fonts\timesi.ttf`，非 Windows 環境要改路徑 |
| 顯示卡（選用） | 原渲染使用 Cycles + OptiX（RTX 5070 Ti） | 只建模與驗證時不需要 |

單位與座標：1 Blender unit = 1 mm，竿沿 +X 軸，竿尖在 x = 0。

## 快速開始

1. **直接看模型**：用 Blender 5.2 開啟下列任一檔案。
   - `shrimp_rod_master.blend`：花紋款，C 排列可見，A／B 已建好但隱藏。
   - `NAGA/naga_shrimp_rod.blend`：NAGA 款（第三版外框，原始尺寸）。
   - `NAGA/archive_v2_ribbon_ribs/drawing_A3/naga_v2_custom_pD.blend`：NAGA 客製尺寸版，竿身已貼 D 款圖案（logo、NAGA 180）。
2. **在 Blender 內重建**：Text Editor 開啟產生器，執行 Run Script。腳本會刪除再重建所有 `SR_*`（花紋款）或 `NG_*`（NAGA 款）物件，場景裡其他物件不動。
3. **用命令列重建**：在 repo 根目錄執行下列指令。Windows 上 Blender 通常不在 PATH，`blender` 要換成完整路徑，例如 `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"`。

   ```bash
   mkdir build
   blender -b --factory-startup --python shrimp_rod_generator.py -- --variant 4 --save build/floral.blend --report build/floral.json
   blender -b --factory-startup --python NAGA/naga_rod_generator.py -- --save build/naga.blend --report build/naga.json
   ```

   - 要一起建 A／B／C 三種排列，把 `--variant 4` 換成 `--master`。
   - 加 `--render 視角=路徑` 會輸出渲染圖，例如 `--render full=build/full.png`。
     - 花紋款的視角：`full`、`quarter`、`closeup`、`ortho`、`comparison`
     - NAGA 款的視角：`hero`、`side`、`detail`、`full`、`variants`
   - 花紋款的輸出目錄要先存在：`--save` 只給檔名（例如 `out.blend`），或 `--report` 指向不存在的目錄，都會出現 `FileNotFoundError`。
4. **檢查結果**：打開 JSON 報告。
   - 花紋款：`cut_through_ok` 應為 `true`，`non_manifold_edges` 應為 `0`。
   - NAGA 款：`openings_by_topology` 應等於 `openings_expected`（75）。
5. **重出 NAGA 竿身印刷稿**：在 `NAGA/archive_v2_ribbon_ribs/drawing_A3/` 用一般 Python 執行，PDF 會寫到 `patterns/layout_d/`。

   ```bash
   python patterns/make_pattern_pdf.py   # 側視圖，A3
   python patterns/make_flat_pdf.py      # 1:1 展開圖，A4
   ```

## 專案目錄結構

```text
shrimp-rod-blender/
├── shrimp_rod_generator.py        # 花紋款產生器
├── shrimp_rod_master.blend        # 花紋款主檔（C 可見，A／B 隱藏）
├── shrimp_rod_variant_*.blend     # 單一排列版本（4 朵、3 朵、4／3 交錯）
├── 1104.png                       # A／B 排列比較圖
├── renders/                       # 花紋款渲染圖
├── validation/                    # 花紋款驗證報告
├── drawing_A3/                    # 花紋款 123 mm 握把 A3 工程圖
├── reference/                     # 花紋款參考圖（第三方資料不上傳）
├── docs/
│   └── floral_rod.md              # 花紋款完整技術說明
├── PRISM/
│   └── packaging/                 # 釣線圓標、規格貼紙與吊卡：點陣原稿轉 .ai／PDF 的腳本與成品
└── NAGA/
    ├── naga_rod_generator.py      # NAGA 款產生器（第三版外框）
    ├── naga_shrimp_rod.blend      # NAGA 款主檔
    ├── renders/                   # 第三版渲染圖與第二／三版比較圖
    ├── validation/                # 驗證報告
    ├── drawing_A3/                # A3 工程圖
    ├── archive_v1_flat_lattice/   # 第一版外框
    ├── archive_v2_ribbon_ribs/    # 第二版外框
    │   └── drawing_A3/            # 客製尺寸版：模型、A3 工程圖、渲染腳本
    │       ├── renders/           # 渲染圖（pD＝D 款圖案；web/ 是首頁用的縮小版）
    │       ├── patterns/          # 竿身圖案：提案、D 款排版、印刷稿 PDF
    │       └── design_sheet/      # 竿身設計稿 PDF
    ├── behance/                   # Behance 專案：渲染腳本、10 張渲染圖、交接筆記
    ├── packaging/                 # 包裝紙卡刀模（兩版）與產生腳本
    └── reference/                 # 設計參考板
```

## 已知限制

- **尺寸都不是實測值，不能直接當加工規格。**
  - 花紋款：只有外徑 18、壁厚 1.5、花紋管 90、花紋區 76（mm）是需求方給的暫定值，其餘都由圖片推估。
  - NAGA 款：需求方沒有提供尺寸。外徑、壁厚、外框長度沿用花紋款，其餘依參考圖比例估計。全長 729.55 mm 只是暫填的值。
  - NAGA 客製尺寸版：前箍 Ø6、前錐 40、外框長 90、外框 Ø19／Ø16、Ø4 內管貫穿到前端，是需求方在圖上手寫標記的值；其餘仍是估計，待確認的項目列在該資料夾的 README。
  - NAGA 180 竿身圖案（D 款）：各段長度、logo 長 17.5、品名字高 2.6（mm）是照參考稿的比例定的，不是需求方指定的數字。竿身長 600 mm 是暫定值，不是 180 cm 竿的實際尺寸。
- NAGA 款的第二版和第三版外框還沒選定。
- NAGA 180 竿身圖案的編織是點陣圖放大來的，放大 4 倍以上邊緣偏軟。正式製版建議重畫成向量檔。
- 1:1 展開圖是照模型的側面投影換算的。編織在離正面 90° 的地方會被拉長、偏糊，從正面看不出來；要四周都清楚，編織得重畫成真正繞一圈的圖案。
- 包裝刀模不是 Illustrator 原生檔，還沒有在 Illustrator 裡實際開過，送印前要先開一次確認。第一版的花紋圖放大後只剩 85 dpi。
- `NAGA/drawing_A3/` 的工程圖是依第一版外框畫的，跟現行模型不符，不可用於打樣。客製尺寸版有自己的工程圖，在 `NAGA/archive_v2_ribbon_ribs/drawing_A3/`。
- `reference/` 裡的需求方對話截圖與工廠參考圖沒有上傳到 repo。

## 文件索引

| 文件 | 路徑 | 說明 |
| --- | --- | --- |
| 花紋款技術說明 | [docs/floral_rod.md](docs/floral_rod.md) | 參數表、花朵排列規則、驗證結果、各尺寸的來源 |
| 花紋款驗證報告 | [validation/VALIDATION.md](validation/VALIDATION.md) | 幾何檢查明細 |
| 花紋款 123 mm 握把工程圖 | [drawing_A3/README.md](drawing_A3/README.md) | 段長決定、版面、重製步驟 |
| NAGA 握把工程圖 | [NAGA/drawing_A3/README.md](NAGA/drawing_A3/README.md) | 尺寸來源、線稿做法、重製步驟 |
| NAGA 客製尺寸版 | [NAGA/archive_v2_ribbon_ribs/drawing_A3/README.md](NAGA/archive_v2_ribbon_ribs/drawing_A3/README.md) | 尺寸決定與待確認項目、竿身圖案（提案、D 款排版、貼圖與打光）、印刷稿與設計稿的做法 |
| NAGA 客製尺寸版握把工程圖 | [NAGA蝦竿握把_v2_A3.pdf](NAGA/archive_v2_ribbon_ribs/drawing_A3/NAGA蝦竿握把_v2_A3.pdf) | A3，握把段 171.35 mm，不含竿身 |
| NAGA 180 竿身圖案（D 款） | [NAGA180竿身圖案_D款.pdf](NAGA/archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/NAGA180竿身圖案_D款.pdf) | A3 側視圖：各段位置與長度、logo 與品名大小、色票 |
| NAGA 180 竿身圖案展開圖 | [NAGA180竿身圖案_D款_展開圖1比1.pdf](NAGA/archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/NAGA180竿身圖案_D款_展開圖1比1.pdf) | A4，1:1，照實際大小列印；含裁切記號與比例尺 |
| NAGA 180 竿身設計稿 | [NAGA180蝦竿_竿身設計稿.pdf](NAGA/archive_v2_ribbon_ribs/drawing_A3/design_sheet/NAGA180蝦竿_竿身設計稿.pdf) | 600 × 172 mm，握把與竿身分三排的正側面圖 |
| NAGA 包裝刀模 | [NAGA/packaging/README.md](NAGA/packaging/README.md) | 兩版的尺寸決定與待確認項目、花紋圖解析度限制、重製步驟 |
| NAGA 180 Behance 專案 | [NAGA/behance/HANDOFF.md](NAGA/behance/HANDOFF.md) | 現況、待辦、打光與材質經驗；重出圖的步驟在同資料夾的 [README](NAGA/behance/README.md) |
| PRISM 圓標、規格貼紙與吊卡 | [PRISM/packaging/README.md](PRISM/packaging/README.md) | 向量與點陣的分界、暫定尺寸與待確認項目、已知限制、重製步驟 |
| NAGA 產生器說明 | [NAGA/naga_rod_generator.py](NAGA/naga_rod_generator.py) 開頭註解 | `RUN_CONFIG` 參數、鱗片外框網格的做法 |

## 維護者資訊

- **專案**：蝦竿握把外觀開發（花紋鏤空款、NAGA 鱗片款）
- **Owner**：[@theyue2001](https://github.com/theyue2001)
- **主要平台**：Blender 5.2 LTS（Windows）
