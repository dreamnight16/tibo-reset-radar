**言語：** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo Reset Radar

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="依存関係ゼロ">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/live-reset.dreamnight.net.cn-59AAA5" alt="公開中">
</p>

**Tibo が Codex の利用枠をリセットしたかどうか**をリアルタイムで検出し、次回のリセット時間帯を予測します。

Tibo とは [Thibault Sottiaux](https://x.com/thsottiaux) —— OpenAI Codex のプロダクト責任者で、コミュニティから「リセットの神」と呼ばれています。彼は Codex の利用枠リセットボタンを握っており、予告なしに全ユーザーの利用枠をリセットすることがよくあります。本プロジェクトは彼の公開投稿を監視し、新しいリセットを検出すると即座に記録し、過去の傾向から次回リセットの確率と時間帯を推定します。

**公開サイト：** <https://reset.dreamnight.net.cn>

---

## 機能

| 機能 | 説明 |
| --- | --- |
| **リアルタイム検出** | 5 分ごとにデータソースを巡回し、新しいリセット・状態変化・利用枠関連の投稿を検出します。 |
| **イベント分類** | 「枠リセット / リセット確認 / リセットカード配布」の 3 種類を自動判別し、日付ごとに記録します。 |
| **確率予測** | 過去の間隔分布から、今後 24h / 48h / 72h / 7 日のリセット確率を算出します。 |
| **時間帯予測** | Tibo の操作時間帯の傾向を踏まえ、北京時間の具体的な時間帯（例：`10月15日 07:30–12:30`）に絞り込みます。 |
| **ダッシュボード** | 予測・状態・90 日統計・タイムライン・Tibo の原文・イベント履歴をリアルタイム表示します。 |
| **依存関係ゼロ** | バックエンドは Python 標準ライブラリのみ。フロントエンドは素の HTML/CSS/JS でビルド不要です。 |

---

## データソース

データはサードパーティの集約サイト **AIHOT · Tibo Reset Monitor**（`https://aihot.news/codex-reset`）から取得します。10 分ごとに更新され、Tibo の公開 X 投稿、推定された北京時間の有効時間帯、対象範囲、履歴カレンダーをまとめています。

- **X API トークン不要**。X のスクレイピングやログインも不要です。
- 1 回の取得で約 90 日分のイベント履歴と日ごとの種別が得られます。
- サードパーティのページであり OpenAI 公式ではありません。Tibo の公式発言が優先されます。

> 補足：コミュニティの `orange90/tibo_reset_reminder_skill` には公開フィードがありますが、**2026-08-23 以降機能していません**（執筆時点で 28,594 回連続失敗）。そのため本プロジェクトは独自の収集・予測パイプラインを実装し、領域の考え方のみを参考にしています。

---

## クイックスタート

**Python 3.11+** が必要です。サードパーティ製パッケージは不要です。

```bash
# サーバー起動（既定 http://127.0.0.1:8787）
python -m app.main

# 1 回だけ巡回して予測サマリーを表示
python -m app.main --once

# オフライン：ローカルキャッシュから予測を表示
python -m app.main --predict

# ポート指定
python -m app.main --port 9000
```

Windows では `run.bat` をダブルクリック、macOS / Linux では `./run.sh` を実行します。

起動後、ブラウザで **http://127.0.0.1:8787** を開くとダッシュボードが表示されます。

---

## ディレクトリ構成

```
tibo/
├── app/
│   ├── main.py       # ローカル入口：設定読込、サーバー起動 / 単発巡回
│   ├── server.py     # ローカル HTTP サーバー + バックグラウンド巡回 + JSON API
│   ├── sources.py    # aihot.news の収集と解析（月別ページを並列取得）
│   ├── predict.py    # 予測エンジン（対数正規の間隔モデル + 時間帯モデル）
│   ├── engine.py     # オーケストレーション：収集 -> 検出 -> 予測 -> 永続化
│   ├── viewapi.py    # ステートレスなビュー構築（サーバーレスで再利用）
│   ├── store.py      # ローカル JSON 状態の永続化
│   └── util.py       # HTTP、タイムゾーン（太平洋/北京）、テキスト処理
├── api/              # Vercel サーバーレス関数（view / health / refresh）
├── public/           # 静的フロントエンド（ローカルサーバーも同源で配信）
├── tests/            # 標準ライブラリによるユニットテスト
├── data/             # ローカル実行時状態（state.json、自動生成）
├── vercel.json       # Vercel デプロイ設定
└── config.json       # ローカル設定
```

---

## デプロイ（Vercel）

公開 URL：**https://reset.dreamnight.net.cn**

静的フロントエンド（`public/`）と Python サーバーレス関数（`api/`）の構成です。関数は `app/` の収集・予測ロジックを再利用し、永続状態を持たず、48 時間以内のイベントを「新規」とみなし、ウォームインスタンス内で 5 分間キャッシュします。

```bash
vercel deploy --prod
```

注意点（実際にハマった箇所）：

- **Framework Preset は必ず `Other`** にします。`Python` と判定されると Vercel が単一のアプリ入口を要求し、ビルドが失敗します。
- `.vercelignore` で `main.py` / `app/main.py` / `app/server.py` を除外する必要があります。Python ビルダーがアプリ入口と誤判定します。
- `includeFiles` は**文字列**の glob のみ受け付けます（配列はエラー）：`app/{__init__,util,sources,predict,viewapi}.py`。
- デプロイ保護を無効化（`ssoProtection: null`）しないと、リンクに Vercel ログインが要求されます。

---

## HTTP API

| メソッド | パス | 説明 |
| --- | --- | --- |
| GET | `/api/view` | 完全なビュー：予測、状態、統計、イベント、タイムライン、ヘルス |
| GET | `/api/health` | サービスと巡回のヘルス |
| POST | `/api/refresh` | 強制的に更新 |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

---

## 予測モデル

予測は**ブラックボックスではなく**、`app/predict.py` にすべて実装されています。

1. **間隔分布**：直近約 90 日の「枠リセット」日を取り、隣接する間隔を計算して**対数正規分布**を当てはめ、条件付き生存確率 `P(T ≤ 経過時間 + h | T > 経過時間)` で今後 24/48/72 時間と 7 日の確率を求めます。
2. **中央残存時間**：条件付き確率が 50% に達する時刻を基準日とし、単発の長い間隔（例：19 日）に引きずられないようにします。
3. **時間帯モデル**：Tibo は太平洋時間の夕方（16:30–21:30）にボタンを押すことが多く、これは北京時間の翌朝にあたります。夏時間は `07:30–12:30`、冬時間は `08:30–13:30` です。予測日はこの時間帯に絞り込まれます。

データソースが**発表済みで未反映のリセット**を示している場合は、その時間帯をそのまま採用し「発表済み · 高信頼」と表示します。

### 制約

- リセット間隔のばらつきは大きく（過去の標準偏差は約 ±4.5 日）、連日リセットの集中期もよくあるため、確率は**目安**であり保証ではありません。
- 履歴は約 90 日分のみです。サンプルが少ない場合は予測を出しません。
- Tibo が発表していない計画的なリセットは予測できません。

---

## デザイン

フロントエンドは **DNDL v1.0（DreamNight Design Language）** に厳密に従っています。

- 直角のジオメトリ（`border-radius: 0`）。角丸カードやピル型ボタンは使いません。
- 大きなブランドのベタ塗りブロック（予測ブロックはブランド Teal）。文字は意味論的な `--dn-text-on-color` でコントラストを確保します。
- 表現力のあるタイポグラフィ：Display は 300 ウェイト、Kicker は大文字＋字間。
- 階層は影で表現（ホバー時のみ浮上）。トップバーは Acrylic と不透明フォールバックを併用します。
- モーションは状態を説明し、`prefers-reduced-motion` に対応します。データ更新時にページ全体の入場アニメーションを再生しません。

デザイントークンは `public/vendor/dndl/` にあり、ブランド値は一切変更していません。

---

## 免責事項

本プロジェクトはサードパーティの監視ツールであり、**OpenAI とは無関係**です。予測はすべて公開履歴に基づく経験的な推定です。Tibo の公式発言と、Codex 内での実際の使用量を優先してください。

---

## 関連プロジェクト

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — 本プロジェクトを掲載している個人ポータル
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL v1.0 ブランド仕様

---

## ライセンス

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
