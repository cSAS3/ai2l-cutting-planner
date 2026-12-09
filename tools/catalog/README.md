# カタログ管理（初回導入用）

既存教材・ルートREADME・リポジトリ名・Pages設定を変更しない。`catalog/` だけに公開入口を追加する。Python 3.10+（標準ライブラリ）でJSONからHTMLを生成する。ブラウザの実行時にJSONの取得は不要。

```sh
python -B tools/catalog/catalog_tool.py build
python -B tools/catalog/catalog_tool.py check
python -B tools/catalog/test_catalog.py
```

- `catalog/catalog.json` は教材の見出し・入口・資料・ライセンス情報の管理台帳。`catalog/index.html` は生成物。手で両方を編集しない。
- `baseline.json` は2026-12-09の調査コミットの74 blob（すべて100644）のパス、Git blob SHA-1、バイト数。ツリーIDを再計算して確認する。サイズはGitHub APIのメタデータでありツリーIDには含まれない。
- `protected_routes.json` は今回の優先21 URL。添付案の15経路に、公開Qiita本文・掲載図の原URLから確認した集団のゆらぎの図5点と量子ビット順序の例題CSVを加えた。入口の別名と配布ZIPも含む。全ての外部記事やリンクを網羅した台帳ではない。
- `check --git-check` は**初回導入専用**。実リポジトリの基準コミットと台帳を照合し、レビューした7ファイルの追加以外（既存変更、削除、想定外のファイル、未ステージの追跡ファイル変更、未追跡ファイル）を拒否する。クリーンなcloneで使用する。追加後のコミットも検査できる。Gitの追跡対象外・無視ファイルは検査範囲外。
- `live` は公開URLをGETし、基準コミットのblobとの一致とZIP CRCを検査する。リダイレクトは自動追跡しない。HTTP 200でも別の内容なら失敗する。Pagesによる変換やデプロイ差、通信障害などでも不一致になるので、失敗をリンク切れと即断しない。ネットワークが必要。公開前後に同じ基準で実行する。

```sh
# 初回導入: 承認済みの隔離作業ブランチでのみ
# git add catalog tools/catalog
python -B tools/catalog/catalog_tool.py check --git-check
python -B tools/catalog/catalog_tool.py live --report ../live_report.json
```

## 次の教材を追加するとき

初回の基準スナップショットと検査ログを別途保存してから、次の管理対象コミットを決める。台帳のsnapshot_commit/snapshot_dateとbaseline.jsonを整合させる（実際のGitツリーを取得し全パス・ハッシュ・サイズを更新。100644以外のファイルやサブモジュール等を使う場合はツリー再構成法を見直す）。新しい教材をitemsに1件追加し、既存のrouteを維持したままprotected_routes.jsonにも追記する。生成→check→テスト→実際の公開先の検査を行う。件数固定の回帰試験は変更理由を記録して更新する。初回の`--git-check`の許可差分は再利用せず、今回の差分を別の基準でレビューする。

調査時点のソースへのリンクは一括して新しい調査コミットに更新される。個別教材の正式版や論文で使用した版を恒久的に記録する機構はまだない。その場合は別の版台帳、固定コミット・Release・保存物のハッシュ・実行環境を追加する。Releaseは今回作成しない。

## 今回はやらないこと

リポジトリ改名、既存HTMLの移動・統合、既存READMEの変更、GitHub Actionsの自動デプロイ設定、教材の科学計算の再検証、各教材のライセンス再設定、公開・運用実績の主張は行わない。カタログのリンクは利用者が明示的にクリックしたときに外部へ移動する。

## ライセンス

このカタログの7ファイルには、[リポジトリのMITライセンス](../../LICENSE)を適用します。

- `catalog/` の `catalog.json` と `index.html`
- `tools/catalog/` の `baseline.json`、`protected_routes.json`、`catalog_tool.py`、`test_catalog.py`、この `README.md`

各教材のコード、説明、図、データの利用条件は、各カードから参照できる教材別のライセンス文書に従ってください。
