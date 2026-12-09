# Keshin2D Unlimited

> ⚠️ **WORK IN PROGRESS — UNFINISHED**
>
> This repo is still a work in progress, especially the `qfull` full-body model (v1). Known defects: yaw ±30 slices the face into horizontal bands with white gaps; white layer lines at the front (hair, forehead, jaw, neck, chest); blink and smile don't animate yet; mouth open doesn't work (it renders misplaced under the chin); the default view is bust framing, not full-body. The bust `q` model is in better shape but is also still being refined. Expect rough edges until the face rig is fixed.

<p align="center"><strong>日本語</strong> | <a href="README.en.md">English</a></p>

<p align="center"><strong>キャラクターの絵を、ブラウザで動かす 2D アバターです。絵 1 枚から、自分のキャラクターのモデルも作れます。</strong></p>
<p align="center"><strong>A 2D avatar that runs in your browser, with tools to build your own model from one character picture.</strong></p>

<p align="center">
  <a href="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue">
  <img alt="Runs in the browser: WebGL2" src="https://img.shields.io/badge/Browser-WebGL2-0078D6">
  <img alt="Runs offline" src="https://img.shields.io/badge/Runs-offline-brightgreen">
  <a href="https://x.com/kakowara24"><img alt="X: @kakowara24" src="https://img.shields.io/badge/X-%40kakowara24-000000?logo=x&logoColor=white"></a>
</p>

<p align="center">
  <img src="docs/images/keyvisual.jpg" width="800" alt="Keshin2D Unlimited ver1 と、同梱のあくまとうさぎ">
</p>

パーツに分けた絵を WebGL2 でメッシュ変形して、顔の向き・視線・まばたき・表情・口・髪と飾りの揺れを、毎フレーム描きます。専用のモデリングソフトは要りません。動かすのに要るのは、Python とブラウザだけです。

Keshin2D Unlimited は、ろてじんさんの [Keshin2D](https://github.com/rotejin/Keshin2D)（MIT License）をもとに、全身のモデル・ふわふわの動き・顔の仕上げを標準にした版です。同梱の「うさぎ」と「あくま」は、作者の絵 1 枚ずつから、このリポジトリの道具と手順で作った、全身のモデルです。

## 必要なもの

- **Python 3.8 以上**（標準のライブラリだけで動きます。追加のインストールは要りません。3.10・3.12 で確かめています）
- **WebGL2 が使えるブラウザ**（Google Chrome・Microsoft Edge で確かめています。Firefox・Safari は確かめていません）
- **OS**: Windows で作り、実際に動かして確かめています。**macOS・Linux は、GitHub Actions の実行環境（画面を出さない Chrome・GPU なし）で、`start.sh` での起動と、表示・操作の検査が通る所まで**確かめています。実際の Mac・Linux の画面で、人が動かした確認は、まだしていません

自分のキャラクターを作る場合は、さらに次のものが必要です（くわしくは [partsgen/README.md](partsgen/README.md)）。

- Python 3.10 以上（`numpy`・`opencv-python`・`pillow`）、Node.js 22 以上
- **画像生成ができる Codex CLI**（OpenAI。利用には、OpenAI の契約が要ります。Windows の Codex アプリ同梱の物で確かめています）
- Real-ESRGAN（絵の拡大に使います。Vulkan に対応した GPU が要ります。同梱はしていませんが、準備のコマンド 1 つで、配布元から取ってこられます。[partsgen/UPSCALER.md](partsgen/UPSCALER.md)）
- AI のコーディングエージェント（Claude Code など。作業を進めさせます）

## まず同梱のモデルで動かしてみる

このページの **Code → Download ZIP** で取得して展開するか、`git clone` します。そのフォルダの中で、次のどれかで起動します。

| OS | 起動のしかた |
|---|---|
| Windows | `start.bat` をダブルクリック |
| macOS・Linux | ターミナルで `./start.sh`（実行できないときは `sh start.sh`。ZIP で取ると、実行の権限が外れることがあります） |
| どれでも | `python tools/serve.py`（`python3` の環境もあります） |

ブラウザが開いて、うさぎ（`usagi`）が表示されます。Google Chrome があれば Chrome、無ければ既定のブラウザで開きます。
開いた窓（黒い画面）が、表示用の小さなサーバーです。止めるときは、その窓で Ctrl+C を押すか、窓を閉じます。

- **モデルの切り替え**: パネルのいちばん上の欄で、同梱のうさぎ・あくまや、自分で作ったモデルを切り替えられます。最初から別のモデルで開くときは `start.bat --model <名前>`（`./start.sh --model <名前>`）。
- 番号 8770 のポートを使います。使われていれば、空いている番号を探します（最大 20 個先まで）。`--port 番号` でも指定できます。
- `index.html` をダブルクリックして直接開くと、動きません（ブラウザが、ファイルからの読み込みを止めるため）。必ず上の方法で開いてください。

![ふだんの画面](docs/images/viewer.jpg)

## できること

- **動かし方は 3 つ**: マウス（カーソルの方を向く）・Web カメラ（顔の動きに合わせる）・おまかせ（ひとり芝居）
- **表情**（エンジンには 22 個。キャラごとに使う物を選びます。うさぎは 12 個）と、マイクの口パク（声の母音で、口の形も変わります）
- **全身とふわふわの動き**: 体の上下の弾み・腰と脚・体のひねり。髪・うさ耳・スカート・ペチコート・腕・リボン（あくまは、羽・しっぽ・パーカーの紐）の揺れを、好みの強さに調整できます
- **OBS** のブラウザソースに、透過で出せます
- **絵 1 枚から、新しいキャラを作れます**（画像生成と、同梱の道具で。[自分のキャラクターを作る](#自分のキャラクターを作る)）
- カメラの映像・マイクの音は、ブラウザの中だけで処理します。外へは送りません
- カメラの映像そのものは、画面に出しません（配信に、うっかり顔が写らないように）。右下の確認の小窓には、読み取った点と線だけを描きます（顔は青・体は緑・手は赤）。小窓は ✕ で消せ、パネルの「カメラの確認を右下に出す」で、また出せます
- カメラで読み取る物（顔・体・手）は、パネルの「トラッキング」で、それぞれ入れたり外したりできます（「カメラ」を押すたびに、顔だけに戻ります）。体と手は、今は確認の小窓に描くだけで、アバターの動きには、まだ使いません。入れるほど重くなります（小窓の「読み取り ○ ms」が、重さの目安）

## 同梱のモデル

**うさぎ（`usagi`）** — 全身のモデル。うさ耳・スカートと白いペチコート・腕（肩と肘）・胸と袖のリボンが揺れ、体が上下にふわっと弾みます。髪飾りのうさぎは、ときどき、きょろきょろ・まばたきをします。

- モデル: `models/usagi/`
- 設定（`char.json`）・画像生成への指示文（`prompts/`）・元の絵（`src.png`）: `partsgen/chars/usagi/`（新しいキャラを作るときの手本）
- うさぎの絵の利用条件は、プログラムの MIT とは別です（[ライセンス](#ライセンス)）。

**あくま（`akuma`）** — 全身のモデル。羽・しっぽ・パーカーの紐が揺れ、口を開けると、小さなキバが 1 本のぞきます。目の高さ・閉じた目の位置・口の大きさ・二重の線は、書き出しのとき、元の絵に合わせて自動で決めています（`char.json` の `"auto_calib": true`）。

<p align="center">
  <img src="docs/images/akuma.jpg" width="640" alt="同梱のあくまの、表情と向き">
</p>

- モデル: `models/akuma/`
- 設定・指示文・元の絵: `partsgen/chars/akuma/`（脚を描き足した全身のキャラ・自動の合わせの手本）
- あくまの絵も Kakko の作品で、利用条件は、うさぎの絵と同じです（プログラムの MIT とは別。[ライセンス](#ライセンス)）。

## Q models (q and qfull) — in English

This repository also ships two models of the character Q, a kawaii catgirl with black hair, cat ears and a tail, and golden eyes. They are not part of the upstream Keshin2D Unlimited release; they were built in this fork.

**q** — a bust (upper-body) model, 35 layers, built from Q's default avatar picture. Model: `models/q/`. Settings (`char.json`) and the builder script: `partsgen/chars/q/`.

**qfull** — a full-body model, 45 layers, built from a full-body picture of Q (black lace top, black skirt, thigh-high stockings, boots). The legs are split at the hip and knee with `legIK`, and the skirt, tail and arms swing with the physics presets. Model: `models/qfull/`. Settings (`char.json`) and the builder script: `partsgen/chars/qfull/`.

How to run them:

```sh
python3 tools/serve.py --model q
python3 tools/serve.py --model qfull
```

Then open `http://127.0.0.1:8770/index.html?model=q` (or `?model=qfull`) in a browser. The model selector at the top of the panel also switches between `usagi`, `akuma`, `q` and `qfull`.

How they were built: unlike the bundled models, `q` and `qfull` were not made with the Codex image generator and `pipeline.py`. Both were segmented from a single source picture with local tools (Python/OpenCV) by the builder scripts `partsgen/chars/q/build_q.py` and `partsgen/chars/qfull/build_qfull.py` (run them with the virtual-environment Python; they write `models/q/` and `models/qfull/`). The eyes use the same approach as the bust model's sleepy-eye fix: the lid lines are opened, the sclera is rebuilt inside the eye opening only, and the iris is sized to the measured real iris. Layer alpha is kept clean (no inpaint bleed, no alpha floor) so layer bounding boxes do not show as white rectangles.

The full English guide, including this section, is in [README.en.md](README.en.md).

## 画面の操作

左のパネルは、上から 3 つに分かれています。ふだん使うのは、いちばん上だけです。

**ふだんの画面**

| 操作 | 内容 |
|---|---|
| モデル | いちばん上の欄で、モデルを切り替えます（同梱のうさぎ・あくまと、自分で作ったモデル。1 体だけのときは、名前が出ます） |
| 動かし方 | マウス（カーソルの方を向く）・カメラ（Web カメラで、顔の動きに合わせる）・おまかせ（約 14 秒のひとり芝居を、くり返す）。「マウス」を押すと、表情も通常に戻ります |
| マイクで口パク | 声に合わせて口を動かします。声の母音（あいうえお）で口の形も変わります。右に、音の大きさが出ます |
| 口パクデモ | 音を出さずに、話している口を見せます |
| 表情 | 通常を入れて 22 個。よく使う 8 個（通常を含む）は上に並び、数字キー（1〜8）でも切り替えられます。残りは「ほかの表情」の中です |
| 背景 | 明るい色・暗い色・白・緑（クロマキー）・透過 |
| 配置 | 画面をドラッグで位置、ホイールで大きさ、ダブルクリックで元に戻す |
| 隠す | 操作パネルを隠します（H キーでも切り替え）。隠したあとは、マウスを動かすと、左上に、パネルを出すボタン（☰）が出ます |

**好みに合わせる**（押すと開きます）

| 項目 | 内容 |
|---|---|
| 動きの好み | 髪と飾りの揺れ・体の動き（呼吸・ゆれ）・瞳のぷるんを、そのキャラの初期の動きに対する割合（100% が初期）で決めます。「おちついた・ふつう・元気」で、まとめて切り替えられます。値を変えると、ためしに顔を振って見せます |
| 飾りごとに決める | そのキャラに付いている飾り（リボン・鎖・ピアスなど）を、1 つずつ決められます。キャラによって、数と名前が変わります |
| 向きの上限 | 9 方向のボタンを押すと、その向きの上限いっぱいで顔が止まります。止めたまま、左右・上・下・かしげの上限を動かして決めます |
| マイクの口パク | 口パクの大きさ、小さい音を無視、声の高さ。口の形が声と合わないときは「声を覚えさせる」（「あ」から「お」まで、順に案内します） |
| 母音の口の大きさ | 母音を押すと、その口の形で止まります。開き・幅・上下の位置を決められます |

**キャラを作る人向け**: キャラの初期値を決めるための、細かい項目です（手で動かす、顔の動き・髪の揺れのくわしい値、揺れ物ごとの値、瞳の動き、「今の調整値を書き出す」）。ふだん使うだけなら、開かなくてかまいません。

調整した値と配置は、ブラウザに保存されます（モデルごと。ポートの番号が変わると、別の保存になります）。「好みを全部もとに戻す」で、そのキャラの初期値に戻せます。

### OBS で使う

パネルのいちばん下の「OBS 用の URL をコピー」を押すと、今の配置・動かし方と、調整した値を入れた URL ができます。それを、OBS の「ブラウザ」ソースの URL に貼ります（サーバーは起動したままにします）。
調整した値は、ブラウザに保存されるだけなので、OBS（別の保存場所を持ちます）には、この URL で渡します。調整を変えたら、もう一度コピーして貼り直します。

手で書くときの、いちばん短い形は次のとおりです（`model=` は、使うモデルの名前）。

```text
http://127.0.0.1:8770/index.html?model=usagi&ui=0&bg=transparent
```

`ui=0` で操作パネルを出さず、`bg=transparent` で背景を透過にします。幅と高さは、配信の画面に合わせてください。

**OBS の上での動きは、まだ確かめていません**（マウス追従・Web カメラ・マイクが、OBS のブラウザソースの中で使えるかを含めて）。
うまく動かないときは、ふつうのブラウザで `bg=green`（緑の背景）にして開き、その窓をウィンドウキャプチャして、クロマキーで抜く方法もあります。

### URL の指定

`index.html?` のあとに `&` でつなげて書きます。

| 指定 | 例 | 内容 |
|---|---|---|
| `model` | `model=usagi` | 開くモデル（`models/` の中のフォルダ名。書かなければ `usagi`） |
| `hair` | `hair=0` | 髪を出さない（顔の確認用。指定しなければ髪を出す） |
| `ui` | `ui=0` | 操作パネルを出さない |
| `bg` | `bg=transparent` | 背景（`room`・`dark`・`white`・`green`・`transparent`） |
| `mode` | `mode=demo` | 動かし方（`mouse`・`camera`・`demo` = おまかせ） |
| `exp` | `exp=笑顔` | 表情。指定すると、その表情で止めて表示します |
| `yaw`・`pitch`・`roll` | `yaw=20` | 顔の左右・上下・かしげ（度）。指定すると、その向きで止めて表示します |
| `cx`・`cy`・`zoom` | `zoom=2&cy=800` | 表示の中心と大きさ（指定すると、保存した配置を使いません） |

ほかに、「キャラを作る人向け」のスライダーの項目も、名前で指定できます（例: `yawMax=25`。名前は `js/presets.js` の `PARAMS`・`TUNE`）。調整した値をまとめて渡す `set=` は、「OBS 用の URL をコピー」が作ります。

## 自分のキャラクターを作る

キャラクターの絵 1 枚から、画像生成（Codex CLI）で、パーツを清書した絵を描かせ、同梱の道具で切り出し・配置して、モデルを書き出します。

1. **準備する**
   [partsgen/README.md](partsgen/README.md) の「準備」のとおりに、Python の環境・Real-ESRGAN・Codex CLI をそろえます（そろったかは、コマンド 1 つで確かめられます）。
2. **AI に、絵の場所と名前を渡す**
   AI のコーディングエージェント（Claude Code など）を、このフォルダで開きます。[partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) の指示文を貼り、**キャラクターの絵の場所と、付けたい名前（英数字）の 2 行だけ**を書き換えて渡します。
3. **止まる所で、見て決める**
   基準の絵が、そのキャラに見えるか。髪のデザインの案。動かしたときの感触。この 3 か所で、エージェントが止まって確かめます。あとは、エージェントが進めます。

できたモデルは `models/<名前>/` に入り、パネルのいちばん上の欄か、`start.bat --model <名前>` で開けます。

- **指示 1 つで、いつも同じ質の物ができる、という所までは、まだ確かめていません。** これまでのキャラは、どれも、途中で道具と手順書を直しながら通しました。つまずいた所と直し方は、手順書に入れてありますが、直したあとの手順書だけで、新しいキャラを最初から通し直したことは、まだありません（確かめてある範囲は、`partsgen/MASTER_PROMPT.md` の冒頭）。
- 生成結果は毎回異なるため、仕上がりには差が出ます。AI が確認できるのは、止めたコマだけなので、動きの感触は、実際に動かして確かめてください。気になった所は、感じたままの言葉で伝えれば足ります（「紙のようにぺらぺらしている」「耳に通っていない感じがする」など）。
- キャラを作る道具（`partsgen/`）は、Windows で作り、確かめています。macOS・Linux では確かめていません（動かすだけなら、上の「必要なもの」のとおり）。Windows のユーザー名が日本語の PC でも使えます。
- 渡す絵は、自分が使ってよい絵にしてください。
- 新しいキャラの設定（`partsgen/chars/<名前>/char.json`）は、Unlimited の書き方（`"format": 2`）です。書かない項目は、全身・ふわふわの動き・顔の仕上げの初期値になります（くわしくは `partsgen/WORKFLOW.md` の「Unlimited の書き方」）。もとの Keshin2D の書き方の設定（`"format"` が無い物）は、読めません。

同梱のうさぎ（`partsgen/chars/usagi/`）と、あくま（`partsgen/chars/akuma/`）の設定と指示文が、全身のキャラを作るときの手本です。あくまは、元の絵に無い脚を描き足し、自動の合わせ（`auto_calib`）を使っています。

## ドキュメント

| 目的 | 読むもの |
| --- | --- |
| 自分のキャラクターを作る（要るもの・準備・流れ） | [partsgen/README.md](partsgen/README.md) |
| エージェントに渡す指示文 | [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) |
| 手順の全部（準備・工程表（段階 0〜8）・部品ごとの作り方・値と確かめ の 4 部） | [partsgen/WORKFLOW.md](partsgen/WORKFLOW.md) |
| 品質の基準、確かめ方、失敗と直し方 | [partsgen/KNOWHOW.md](partsgen/KNOWHOW.md) |
| コーディング AI 向けの作業の決まり | [AGENTS.md](AGENTS.md) |
| 変更の履歴 | [CHANGELOG.md](CHANGELOG.md) |
| 開発に参加する | [CONTRIBUTING.md](.github/CONTRIBUTING.md) |
| 使わせてもらっている物と、そのライセンス | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

フォルダの構成:

| 場所 | 内容 |
|---|---|
| `index.html`、`js/avatar.js` | ビューアとエンジン（読み込み・組み立て・メインループ） |
| `js/presets.js`・`js/gl.js`・`js/rig.js`・`js/rig_leg.js` | パラメータの表、WebGL、頭と体の立体と姿勢、脚の屈伸 |
| `js/eyes.js`・`js/mouth.js`・`js/sway.js`・`js/hair.js`・`js/physics.js`・`js/pin_eyes.js`・`js/parts.js` | 目と眉、口の位置、髪の揺れ、髪の房、揺れ物、髪飾りの目、レイヤーごとの動かし方 |
| `js/render.js`・`js/input.js`・`js/ui.js` | 描画、入力（マウス・カメラ・マイク・デモ）、操作パネル |
| `js/keyshape.js` | 目と口を、描いた絵（キーの形）の変形で動かす |
| `js/lipsync.js` | マイクの口パク（音の大きさと母音） |
| `models/<名前>/` | モデル（`model.json` と `parts/*.png`）。同梱は `usagi` と `akuma` |
| `models/index.json` | パネルの「モデルを選ぶ欄」に出すモデルの一覧（`tools/serve.py` で開くと、自分で作ったモデルも自動で足されます） |
| `tools/serve.py` | 表示用のサーバー（`start.bat`・`start.sh` が使う） |
| `tools/check_repo.py` | リポジトリの中身が、そろっているかの検査 |
| `tools/release_check.py` | 公開の前の確かめを、まとめて順に走らせる（`--quick` は数秒。全部は、キャラの作業フォルダのある PC で） |
| `vendor/mediapipe/` | Web カメラの顔・体・手の追跡（MediaPipe Tasks Vision 0.10.14 と、Face・Pose（軽い版）・Hand Landmarker のモデル。`SHASUMS256.txt` に、取ってきたときのチェックサム） |
| `partsgen/` | 新しいキャラを作る道具と手順書。`partsgen/chars/` に、ひな形（`_template`）と、うさぎ・あくまの設定・指示文・元の絵 |
| `docs/images/` | この説明に使っている絵 |

サーバーを使わずに、ファイルを置くだけの場所（GitHub Pages など）でも動きます。その場合、モデルを選ぶ欄に出るのは、`models/index.json` に書いたモデルです。

## 新しい版にする

**git で入手した場合**: サーバー（黒い画面）を止める → `git pull` → `start.bat` を開く。

**ZIP で入手した場合**: 新しい ZIP を別のフォルダに展開し、古いフォルダから、自分で作ったモデル（`models/<名前>/`）と、その設定（`partsgen/chars/<名前>/`）を、同じ場所へコピーします。

調整した値は、ブラウザに保存されているので、そのまま使われます。インストールしている物は無いので、やめるときは、フォルダごと削除します（調整した値は、ブラウザの「サイトのデータ」を消すと消えます）。

## 質問・不具合の報告

[Issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) から、テンプレートを選んで書いてください。うまく動かないときの直し方と、書いてほしいことは、[SUPPORT.md](.github/SUPPORT.md) にあります。脆弱性は公開の Issue に書かず、[SECURITY.md](.github/SECURITY.md) の方法で報告してください。

そのほかの作者への連絡は、<https://unlimited.prompton.io/> か、X（[@kakowara24](https://x.com/kakowara24)）へどうぞ。

もとにした Keshin2D の作者は、ろてじんさん（[rotejin/Keshin2D](https://github.com/rotejin/Keshin2D)）です。Keshin2D Unlimited についての質問は、ろてじんさんではなく、こちらへお願いします。

## 名前について

「化身（けしん）」は、英語の avatar（アバター）の、もとの意味の訳語です。名前は、もとにした Keshin2D から受け継いでいます。Keshin2D Unlimited は、Live2D 社の製品ではありません。Live2D のモデルは、読み込めません（モデルは、このリポジトリの形式の `model.json` と、パーツの PNG です）。また、OpenAI・Anthropic・Google の公式ツールではありません。

## ライセンス

- プログラム（`js/`・`tools/`・`partsgen/` ほか）は [MIT License](LICENSE) です（もとにした Keshin2D の著作権表示「ろてじん」を残し、Kakko の著作権表示を足しています）。Apache License 2.0 の物が 2 つあります: `vendor/mediapipe/` に同梱した MediaPipe と、PuruPuru PNGTuber の式と定数を書き直して使った所（`js/sway.js` の瞳のぷるん・`js/input.js` のまばたきの時間）。
- **うさぎとあくまの絵**（`models/usagi/`・`models/akuma/` の絵、`partsgen/chars/usagi/src.png`・`partsgen/chars/akuma/src.png`、`docs/images/` の絵）は、Kakko の作品で、プログラムの MIT とは別の条件です（2 体とも同じ。下の「[うさぎとあくまの絵の利用条件](#うさぎとあくまの絵の利用条件)」）。
- 使わせてもらっている物と、そのライセンス: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

### うさぎとあくまの絵の利用条件

同梱のうさぎとあくま（絵と、絵から作ったモデル）は、次の条件で使えます。

**してよいこと**

- Keshin2D Unlimited で、2 体を動かすこと
- 個人の配信で、2 体を使うこと（広告・投げ銭・メンバー限定などで収益化した配信も、してよいです）
- 表情を足す・モデルを直すなど、Keshin2D Unlimited の中での手直し（個人で使う範囲に限ります）

**してはいけないこと**

- 絵だけを取り出して、再配布すること
- キャラクターを改変すること（上の、個人で使う範囲の手直しは除きます）
- 商用で使うこと（上の、個人の配信の収益化は除きます）

**動画・スクリーンショットを公開するとき**

2 体が映った動画・スクリーンショットを、YouTube や X などに上げるときは、「Keshin2D Unlimited」と書いてください（必須）。GitHub のリンク（https://github.com/sa2kiryo/Keshin2D-Unlimited ）もあると、うれしいです。

自分の絵から作ったキャラクターは、あなたのものです（元の絵の権利と、画像生成サービスの規約に従ってください）。

## English

The full English guide is in [README.en.md](README.en.md).
