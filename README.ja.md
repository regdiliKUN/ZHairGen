[简体中文](README.md) | [English](README.en.md) | **日本語**

# ZHairGen（髪の毛ジェネレーター）

ZBrush 2022 / 2025 用プラグイン：頭皮にマスクを描き、ワンクリックで毛束を生やします。その後は手で自由に調整でき、ワンクリックで断面・溝・分割数を作り直しても、整えた形は失われません。既定では**そのまま 3D プリントできる閉じたソリッド**を生成し、フィギュア制作向けです。

![髪の溝](docs/images/grooves.png)

> 便利だと思ったら ⭐ Star で応援してください！

## 機能

- **マスクから生成**：マスク範囲 = 毛根の分布範囲。数十〜数百本を一度に生やすことも、1〜5 本の大きな毛束だけを生やすこともできます（「マスクで幅を決める」をオンにすると、毛束の幅がマスク全体に広がります）。
- **編集後も更新可能**：Move ブラシや Gizmo のベンドカーブで形を自由に変えたあと「Update Strands」をクリックすると、流れ・ねじれ・部分的な太さは保ったまま断面だけを作り直します。
- **毛束の形**：長さ、幅、扁平度、毛先、根元の幅、最も太い位置（両端が尖り中央が太い柳の葉形の毛束）。
- **流れ**：垂れ下がり、立ち上がり、広がり、放射、まとまり、カール。
- **髪の溝**：2 層（太い溝 / 細い溝）の形状としての溝が毛束の流れに沿って入るので、プリントでも消えません。形を整えたあとから追加できます。
- **毛束 1 本ごとに 1 ポリグループ**なので、個別に分離・調整しやすくなっています。
- カードモード：ゲーム用の片面ヘアカード（UV 付き）。

| 柳の葉形の毛束 | 放射 |
|---|---|
| ![](docs/images/leaf.png) | ![](docs/images/fan.png) |

## インストール

Windows が必要です。

1. **計算プログラム**：[ZHairGenEngine.zip](https://github.com/regdiliKUN/ZHairGen/releases/download/v1.1.0/ZHairGenEngine.zip)（v1.1.0 から変更なし、全バージョン共通）をダウンロードし、リポジトリの `dist` フォルダに解凍します（`dist\ZHairGenEngine\ZHairGenEngine.exe` になります）。
   または自分でビルド：Python 3 + numpy + scipy + pyinstaller を入れて `build_engine.bat` を実行します。
2. `install.bat` を実行して言語を選びます（**3 = 日本語**。1 = 中国語、2 = 英語。日本語版は v1.1.1 で追加）。計算プログラムは `C:\ZHairGen` に、プラグインは ZBrush の `ZStartup\ZPlugs64` に入ります。
   ZBrush が既定の場所にない場合：`install.bat en "D:\あなたの\ZBrush 2025" 2025`。
3. ZBrush を開き、`Ctrl+Shift+L` で `ZStartup\ZPlugs64\ZHairGen.txt` を一度読み込みます。以後は起動時に **Zプラグイン → 髪生成**（英語版は ZPlugin → ZHairGen）に自動で表示されます。
   プラグインを更新するときは、先に同じフォルダの古い `ZHairGen.zsc` を削除し、ZBrush を再起動してから読み込み直してください。

## 使い方

1. 頭のサブツールを選び、Ctrl を押しながら髪を生やしたい場所にマスクを描いて **髪を生成**（英語版 Grow Hair）をクリックすると、新しいサブツール `ZHair_番号` が作られます。
2. 全体の仕上がりが気に入らなければ、スライダーを変えて **再生成** をクリック（同じマスクから生やし直します）。
3. 手で調整したら **毛束を更新** / **毛束を平滑化** をクリック。ZBrush を再起動したあとは、まず **設定を読込** でパラメータをスライダーに読み戻します。
4. サブディビジョン、DynaMesh、結合のあとは「更新」できなくなるので、これらの操作は最後にしてください。

詳しくは [docs/manual.html](docs/manual.html)（中国語）を参照してください（プラグインパネルの「説明書」ボタンでも開けます）。

## 構成

- `engine/` 計算プログラム（Python：numpy + scipy）。`hairgen.py` が中核、`hairgen_cli.py` が `job.txt` を読んで `report.txt` を書きます
- `zscript/generate_plugin.py` ZScript プラグインのソース（中国語 / 英語 / 日本語、2022 / 2025）を `build/` に生成
- `tests/` エンジンのテスト（`python tests/test_engine.py`、`python tests/test_v11.py`）
- `HANDOFF.md` 開発メモと ZScript のハマりどころ
