# Mochi 語言 — Introduction to Compiler 期末專題

作者：呂秉翰 1131522
工具：Python 3 + PLY (課程 Reference #1 用的 lex/yacc 函式庫)

主題：**麻糬 (Mochi)** — 軟軟的、短短的。目標是「比 C 短、比 Python 更少符號」的小語言，
並加上幾個自己設計的新語法：`:=` / `=` 分開、範圍 `1..5 by 2`、`repeat`、`<<`、`|>`。

---

投影片：`slides/Mochi_報告投影片.pptx` (PDF 備份在同一個資料夾)，講稿與老師可能問的問題：`slides/講稿與QA.md`。

---

## 1. 隨身碟免安裝版 (教室電腦不用裝任何東西)

資料夾裡已經放好 PLY (`ply/`)，再放一份 Windows 免安裝 Python (`python/`)，整包就能在任何 Windows 10/11 電腦上離線執行。

**在家用桌機準備 (要網路，只做一次)**
1. 下載的 zip 先按右鍵 → 內容 → 勾「解除封鎖」→ 確定，再解壓縮。(不做的話 Windows 可能一直跳安全警告)
2. 把解壓出來的整個資料夾複製到隨身碟，例如 `E:\compiler-final`。
3. 在隨身碟上雙擊 `prepare_usb.bat`：它會從 python.org 下載官方的 Windows embeddable Python (64-bit) 放進 `python\`，然後自動跑一次範例。
4. 看到第一行 `Hello, Mochi` 就代表隨身碟準備好了。

**在教室**
| 雙擊 | 做什麼 |
|---|---|
| `demo.bat` | 跑麻糬店 demo |
| `stages.bat` | 用 01 範例展示三個階段 (token、AST、執行結果) |
| `run_all.bat` | 所有範例和錯誤範例全跑一次 |
| `terminal.bat` | 開一個命令視窗，可以現場打 `mochi examples\02_if_else.mochi --all` |

`mochi.bat` 是其他 .bat 共用的啟動程式：有 `python\python.exe` 就用它，沒有就改用電腦上已安裝的 Python。

**手動指令 (等同於 .bat 做的事)**
```
python\python.exe mochi.py examples\demo.mochi
python\python.exe mochi.py examples\01_basics.mochi --all
```
`--tokens` 只看 token，`--ast` 只看語法樹，`--all` 三個都印。

---

## 2. 語法速查

| 功能 | Mochi | 對照 C |
|---|---|---|
| 宣告變數 | `x := 5` | `int x = 5;` |
| 改值 | `x = 6`、`x += 1` | `x = 6; x += 1;` |
| 印出 | `say "x =", x` | `printf("x = %d\n", x);` |
| 註解 | `# 單行`、`/* 多行 */` | 同 |
| 四則 | `+ - * / %` | 同 (`7 / 2` 得 3.5，`6 / 2` 得 3) |
| 條件 | `if x > 3 { } else if ... { } else { }` | 不用小括號 |
| while | `while i < 10 { }` | 同 |
| for | `for i in 1..5 { }` (含 5) | `for (int i=1; i<=5; i++)` |
| 間隔 / 倒數 | `for i in 0..10 by 2 { }`、`for i in 3..1 { }` | — |
| 重複 N 次 | `repeat 3 { }` | — |
| List | `a := [1, 2]`、`a[0]`、`a[0] = 9`、`a << 3` | 陣列 |
| 函式 | `fn add(a, b) { give a + b }` | `return` |
| 鏈式呼叫 | `nums \|> sort \|> reverse` | `reverse(sort(nums))` |
| 邏輯 | `and or not true false` | `&& \|\| !` |

內建函式：`len sum max min sort reverse upper str int ask`

---

## 3. 範例檔 (demo 順序建議)

| 檔案 | 展示什麼 |
|---|---|
| `examples/00_stages.mochi` | 最短的例子，配 `--all` 展示 token、AST、執行結果 (先乘後加) |
| `examples/01_basics.mochi` | 變數、四則、say、註解 |
| `examples/02_if_else.mochi` | if / else if / else、and/or/not |
| `examples/03_loops.mochi` | while、for 範圍、by、倒數、repeat |
| `examples/04_lists.mochi` | List：建立、索引、`<<`、改值、走訪 |
| `examples/05_functions_pipe.mochi` | 函式、遞迴、`\|>` 鏈式呼叫 |
| `examples/06_vs_c.mochi` | 投影片第 2 張跟 C 比較的同一個程式 |
| `examples/demo.mochi` | 麻糬店結帳，全部功能一起用 |
| `examples/errors/*.mochi` | 錯誤訊息會指出第幾行 |

---

## 4. 它怎麼運作 (老師最可能問的)

```
原始碼 ──► Lexer ──► token 串 ──► Parser ──► AST ──► Interpreter ──► 輸出
         mochi_lexer.py         mochi_parser.py      mochi_interp.py
```

**第 1 階段 Lexer (`mochi_lexer.py`)**
用正規表示式把文字切成 token。`x := 3` 變成 `ID ASSIGN_NEW NUMBER`。
- `say`、`if` 這些先被當成 ID 比對，再查 `reserved` 表換成保留字。
- 空白、註解直接丟掉；換行只用來數行號，方便報錯。
- `1..5` 能正確切成 `1 .. 5`，因為小數的規則是「數字.數字」。

**第 2 階段 Parser (`mochi_parser.py`)**
PLY 的 yacc 會依照每個 `p_` 函式 docstring 裡的文法，產生 **LALR(1)** 分析表 (125 個狀態，0 個衝突)。
每當一條規則「歸約 (reduce)」時，就執行那個函式，建一個 AST 節點。
- `precedence` 表決定 `1 + 2 * 3` 先乘後加，也決定 `|>` 最後才做。
- `x += 1` 在 parser 裡直接改寫成 `x = x + 1`，這叫 **語法糖**，interpreter 完全不用多寫程式。
- `|>` 也是語法糖：`x |> f(a)` 在 parser 裡就變成 `f(x, a)` 的呼叫節點。

**第 3 階段 Interpreter (`mochi_interp.py`)**
從 AST 根節點開始遞迴地「走」(tree-walking)，每種節點一段處理。
- 變數表 `Env` 一層一層：每個 `{ }` 開一層新的，找變數時往外層找 (scope chain)。
- `:=` 只在目前這層新增，重複宣告會報錯；`=` 一定要找到已宣告的變數，否則報錯。
- `give` 用 Python 的例外 (`GiveSignal`) 一路跳出函式，把值帶回呼叫的地方。

---

## 5. 誠實的弱點 (先想好怎麼回答)

1. **這是直譯器，不是產生機器碼的編譯器。** 前端 (lexer、parser) 跟真正的編譯器一樣，後端是直接執行 AST。課程 Reference #1 的 PLY 範例也是這樣。被問到時可以說：要變成真的編譯器，就是把 interpreter 換成「走 AST、輸出另一種語言或 bytecode」的程式。
2. **用 PLY 做的。** 老師在 Sonata 組的評語提過 PLY「本來就有很多功能」。PLY 只提供「產生 lexer/parser 的工具」，所有 token、文法、AST、執行邏輯都是自己寫的 — 上台要強調自己設計的新語法。
3. **錯誤大多在執行到那一行才抓到** (例如未宣告的變數)，沒有獨立的語意分析階段。語法錯誤則是在執行前就抓到。
4. **只有 List，沒有 Dictionary / Set。** 投影片不要寫沒有做的功能。
5. **`|>` 優先順序最低**：`len(order) / 2 |> int` 是 `int(len(order) / 2)`。要能解釋為什麼。
6. **名字 Mochi**：網路上可能已有同名的小眾語言，想換名字只要換副檔名和投影片上的名稱。

---

## 6. 投影片大綱 (10 分鐘)

1. 名稱與主題：Mochi，軟又短
2. 設計目標：比 C 短，對照表 (第 2 節)
3. 六項基本功能，各一行範例
4. 新語法：`:=`/`=`、`1..5 by 2`、`repeat`、`<<`、`|>`
5. 架構圖：Lexer → Parser → AST → Interpreter
6. 現場 `--all` 展示 token 和 AST
7. Demo：`demo.mochi` 麻糬店結帳
8. 錯誤訊息 demo
9. 限制與未來可以做的 (Dictionary、編譯成 Python)

---

## 7. 出狀況時

- **prepare_usb.bat 下載失敗：** 到 python.org → Downloads → Windows，找 Python 3.12 的「Windows embeddable package (64-bit)」，下載後把 zip 裡的東西全部解壓到 `python\` 資料夾，讓 `python\python.exe` 存在。
- **教室電腦擋 .bat：** 在資料夾的網址列輸入 `cmd` 按 Enter 開命令視窗，再打上面的「手動指令」。
- **教室電腦不能直接從隨身碟執行：** 把整個資料夾複製到教室電腦桌面再跑。
- **畫面跳出 Windows 安全警告：** 選「其他資訊 → 仍要執行」，或回到第 1 節的「解除封鎖」。
- **教室電腦是 Windows 7：** Python 3.12 不支援 Windows 7，只能請老師換一台。
