# ビット順序チェッカー

Seine A. Shintani（新谷正嶺）

例題の測定文字列 `001` は、測定先によってq0またはq1が1だったことを示します。量子ビットqの測定先となる古典ビットcを対応表 `m[q]=c` で指定し、個別の1の割合、2ビットが同時に1になる割合、文字列中の1の個数の分布を調べる教材です。

## すぐに試す

[ブラウザ教材](bit_order_lab.html) は単一のHTMLです。ローカルに保存してChromeで開けます。例題の合成1,000ショットのまま計算すると、同番号への測定で正しく右端をc0と読んだときのP(1)は q0が80%、q1が35%、q2が15%です。「3ビット入替例」で測定先を変え、文字列の意味と集計結果を比べてください。CSV取り込みとJSON保存はブラウザ内で行います。

| 配布ファイル | 用途 |
|---|---|
| `data/demo_counts.csv` | 記事の1,000ショットを模した合成データ。理想シミュレータの出力とも別に用意したもの |
| `code/bit_audit.py`、`code/test_bit_audit.py` | 標準ライブラリによる測定文字列の復号・集計とテスト |
| `code/qiskit_demo.py` | 理想シミュレータのone-hot検算、複数古典レジスタの同一ショットを照合する例 |
| `verification/demo_correct.json`、`verification/demo_wrong.json` | 例題CSVをmsb・lsbの2規約で読み取った結果 |
| `figures/` | 独自の図3枚、教材画面のPNG1枚、one-hotのGIF1点 |
| `code/make_figures.py`、`code/test_browser.py` | 図を再生成するコードと、HTMLをPython結果と比較するオプションの試験 |

## Pythonで再現する

ZIP全体を展開し、このREADMEと同じフォルダーで実行します。集計・テストにはPython 3.10以上の標準ライブラリを使います。

```sh
python code/bit_audit.py data/demo_counts.csv --map 0,1,2 --order msb
python code/bit_audit.py data/demo_counts.csv --map 0,1,2 --order lsb
python code/test_bit_audit.py
```

`--map` はq0から順に測定先のc番号です。`msb` は単一古典レジスタ表示の右端をc0とする規約、`lsb` は左端をc0とする規約です。データの表示規約を明示してください。入力はヘッダー `bitstring,count` と一意の固定幅文字列、非負整数からなるCSVです。1〜12桁、単一古典レジスタ、全ビットの一対一測定を対象にし、総回数は2⁵³−1以下とします。`001` の先頭ゼロを保持してください。

Qiskitの例はPython 3.12.14、Qiskit 2.5.2、NumPy 2.3.5でローカル実行しました。

```sh
python -m pip install qiskit==2.5.2 numpy==2.3.5
python code/qiskit_demo.py
```

測定先を `[2,0,1]` とし、入力ごとに1ビットにだけXを適用した理想回路を32ショットずつ実行すると、q0から順に `100`、`001`、`010` が各32回得られます。実機を接続する工程はありません。

## 図とブラウザの追加試験

`code/test_browser.py` はPlaywrightとChromium、`code/make_figures.py` はPillowと日本語のTrueType/OpenTypeフォントを使います。元のオプション試験はLinux向けです。ブラウザ試験の `executable_path` は `/usr/bin/chromium`、描画コードの `FONT` はLinuxのNoto Sans CJKフォントを指しているため、自分の環境のパスに合わせてください。実行すると `verification/` の画面画像や `figures/` の図を再生成します。

追加の再発試験は `python code/test_file_input.py` です。PlaywrightのChromiumをインストールするか、`--executable` でローカルのChromeパスを指定できます。通常ウィンドウで実行する場合は `--headed` を追加します。CSVエラー時のJSON無効化、読み込み競合、例題のプローブ復元を確認します。

## ライセンス

HTML・Python・READMEはMIT Licenseです。[MIT License](LICENSE-MIT.txt)

著者が作成した例題CSV・結果JSON、図・画面画像・GIFにはCC BY 4.0を適用します。引用元・ライセンスを示し、変更した場合はその旨を記してください。[著者表示と適用範囲](LICENSE-DATA.txt)

