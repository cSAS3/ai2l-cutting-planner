# 1ピクセルより小さな動きは測れるのか？
Seine A. Shintani（新谷正嶺）、2026年。

0.10 pxの移動を与えた合成画像で、最大輝度法、重心法、3点放物線法、ガウスフィッティングを比較します。同じ画像を各手法に渡し、既知の真値との誤差を調べます。

## ブラウザで試す

このディレクトリの [index.html](index.html) がブラウザ教材です。ローカルでは [読者用ZIP](subpixel-kit.zip) を展開し、subpixel_lab.html をChromeで開いてください。ネット接続は不要です。「標準」→「現在の推定を保存」→「+0.10 px」の順に押し、真の変位と4手法の結果を比べます。次に「背景に傾斜」や隣接光源を試して、どの推定値がどちらへ動くかを確かめてください。PythonとHTMLはガウスモデルの探索法と乱数の実装が異なります。記事の数値表を再現するときはPythonを使用します。

## Pythonで数値を再現する

フォルダーのコピーに移動し、次のコマンドを順に実行します。実験を再実行すると、コピー内のdata/とverification/に結果が書き込まれます。必要に応じて python を py または python3 に置き換えてください。

```sh
python -m pip install -r requirements.txt
python code/quick_demo.py
python code/run_experiments.py
python code/make_figures.py
```

図の再生成には日本語フォント（Noto Sans CJK JPなど）、MP4生成にはlibx264に対応したffmpegが必要です。実験の乱数種は20261203です。

| ファイル | 内容 |
|---|---|
| data/benchmark_counts.npz | 7条件×200試行の13列の光子カウント、比較に使う真値、0.10 px変位の前後200組 |
| data/line_video_raw.npz | 60フレーム×9行×13列の光子カウント frames、真の線位置 truth_px、時刻 time_s、各手法の推定値 |
| data/summary.csv、trials.csv、paired_shift.csv | 条件別の誤差と有効数、各試行の推定値、各ペアの変位 |
| data/noise_free.csv、video_tracking.csv | 無雑音の掃引、60フレームの真値と各推定法の時系列 |
| data/frame000_counts.png | 最初のフレームを16 bit PNGで保存した光子カウント |
| figures/、data/synthetic_line_preview.mp4 | 計算に用いた合成画像の図解と観察用動画。MP4は20 fps、GIFは0.5倍速 |
| verification/python_results.json | 同梱結果の乱数種、条件、ソフトウェア版、数値検査 |

```python
import numpy as np
with np.load('data/line_video_raw.npz', allow_pickle=False) as d:
    print(d['frames'].shape)
    print(d['frames'][0].sum(axis=0))  # 最初のフレームの列プロファイル
    print(d['truth_px'][:5])           # 最初の5フレームの真の位置 [px]
```

数値解析には元の光子カウントを使います。GIFとMP4は見やすい明るさ・大きさに変換した観察用です。位置のRMSEは各観測の真値からの距離を、変位のRMSEは2枚の画像から得た変位と0.10 pxの差を評価します。各条件の有効数はsummary.csvのvalid列で確認できます。

## 原著との関係

2014年の研究では顕微鏡で観測した隣接Zディスクについて、各ピークとその左右1画素ずつの計3画素に放物線を当てはめ、頂点間の距離からサルコメア長を求めました。この教材の入力は独立に生成した単一線光源の合成画像です。[原著のFigure 1B](https://doi.org/10.1085/jgp.201311118)

## ライセンス

HTML、code/のPythonコード、requirements.txt、README.mdはMIT Licenseです。許可文はLICENSE-MIT.txtをご覧ください。data/、figures/、verification/python_results.jsonの新谷作成の合成データ・描画物・付随する数値結果はCC BY 4.0です。引用方法はLICENSE-DATA.txtをご覧ください。参照論文の図や顕微鏡の実測データの配布を含みません。
