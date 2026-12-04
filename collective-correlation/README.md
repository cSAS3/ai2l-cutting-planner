# 集団のゆらぎ実験室

新谷 正嶺（Seine A. Shintani）　2026年12月

ONになる確率が同じ100個の部品について、同じ時点の相関や、周期の中でONになりやすいタイミングを変えると、集団のON割合はどう変わるでしょうか。この教材では、コインと位相の二つの教育用モデルを操作して、予測と数値実験の結果を比べられます。図とデータは合成実験または理論計算によるものです。研究との関係を示す図4は著者の模式図です。

## ブラウザで試す

[集団のゆらぎ実験室を開く](index.html)。読者用ZIPを利用する場合はすべて展開し、同じフォルダー内の `index.html` をブラウザで開いてください。HTML教材は1ファイルで動作します。

- 実験1では部品数を100、相関を0にして「200回観測」を押します。相関0.01で同じ操作を行い、部品数を10,000に増やしたときに標本標準偏差がどこへ近づくか比べてください。1回の観測のON割合を1つの値とし、その値の観測回間のばらつきを測ります。
- 実験2では位相をそろえる部品の割合を0%、50%、100%と設定します。個々の確率の周期成分と集団の期待値の振幅を見比べてください。この位相は外部から指定します。

## Pythonで再現する

展開したフォルダーをコピーし、コピーの中で次の順に実行します。依存ライブラリは `requirements.txt` に記載しています。図・GIFを再生成するには、Noto Sans CJK JP、游ゴシック、メイリオなどの日本語フォントが必要です。

```sh
python -m pip install -r requirements.txt
python code/quickstart.py
python code/test_model.py
python code/reproduce.py
```

短いコイン実験はNumPyで実行できます。完全な再生成では、同じコピー内の `data/` と `figures/` に結果を書き込み、`verification/numeric_report.json` を生成します。乱数種は短い実験が42、図表の主実験が20261204です。図の描画はフォントやライブラリのバージョンに依存します。

| ファイル | 見ることができる内容 |
|---|---|
| `code/model.py` | コインの条件付き確率、位相を与えた周期モデル、集団標準偏差の理論値 |
| `data/scaling.csv` | 5つの部品数と4つの相関条件について、各50,000回の集団ON割合と理論値の要約。SDは割合単位で、100倍するとパーセントポイント |
| `data/unit_checks.csv` | 各条件40,000回、100個のON/OFFを直接生成したときの周辺確率・同時ON率・相関 |
| `data/counts_N100_rho*.npz` | 部品数100の3条件について、各回のON個数と共通状態に対する条件付き確率 |
| `data/snapshots_N100.npz` | 図1とGIFに使った120観測回×100個の個別状態と条件付き確率 |
| `data/phase_summary.csv`、`data/phase_trace.npz` | 同位相・等間隔位相それぞれの300反復の要約、および図3用の240時点×100個の個別状態と確率 |
| `figures/` | 図4枚、60フレームのGIF、GIFの静止画 |

例として、次のコードで図1の独立な100個の部品のデータを読み、各観測回のON割合を確認できます。

```python
import numpy as np

with np.load("data/snapshots_N100.npz", allow_pickle=False) as data:
    states = data["independent"]
    print(states.shape)
    print(states.mean(axis=1)[:5])
```

両モデルで扱うのは、人工的に指定した確率や位相と集団の統計量の関係です。生きた心筋・分子モーターの観測値は含みません。モデルから生物学的機能、自発同期や決定論的カオスを実証することはできません。

## 利用条件

著作者は Seine A. Shintani（新谷正嶺）, 2026 です。

| 対象 | ライセンス |
|---|---|
| `code/` のPythonコード、`index.html` のプログラム部分（マークアップ・CSS・JavaScript）、`requirements.txt` | [MIT License](LICENSE-CODE-MIT.txt) |
| このREADME・HTML教材・対応するQiita記事の著者による説明文、`figures/` のオリジナル図・GIF、`data/` の合成データ | [Creative Commons 表示 4.0 国際（CC BY 4.0）](LICENSE-CONTENT-CC-BY-4.0.txt) |

図・データ・説明文を再利用する際の表示例：Seine A. Shintani（新谷正嶺）, 2026「集団のゆらぎ実験室」[教材](https://csas3.github.io/ai2l-cutting-planner/collective-correlation/)、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。改変して利用する場合は、変更した旨も添えてください。

参照論文・リンク先の資料・外部ライブラリには、各権利者の利用条件が適用されます。
