# まるっと予算ナビ＠福岡県（非公式）

福岡県の令和8年度一般会計当初予算（2兆3,000.3億円）が、どこから入り何に使われるかを図で見られる静的サイトです。近隣4県・似た4府県・全国47都道府県との決算比較、県民税の計算、基金と財政指標の推移も見られます。

> [!NOTE]
> 福岡県の公式サイトではありません。原著作者や特定政党の公認プロジェクトでもありません。数字は当初予算（年度はじめの計画）で、年度途中の補正予算や決算とは異なります。

運営：バクモン

## 出典

- 福岡県「[予算議案及び予算に関する説明書](https://www.pref.fukuoka.lg.jp/contents/yosanngiann.html)」の「令和8年度予算に関する説明書（議案その1）」
- 福岡県「[福岡県の人口と世帯（推計）](https://www.pref.fukuoka.lg.jp/contents/fukuokakennojinkoutosetai.html)」（令和8年11月1日現在：5,070,971人）
- 福岡県「[福岡県森林環境税条例](https://www.pref.fukuoka.lg.jp/contents/keepforest-zeijyourei.html)」、福岡市「[個人市民税 所得割の税率、税額控除額](https://www.city.fukuoka.lg.jp/zaisei/zeisei/life/kojinshiminkenminzei/004.html)」
- 総務省「[都道府県決算状況調](https://www.soumu.go.jp/iken/zaisei/r06_todohuken.html)」「[都道府県財政指数表](https://www.soumu.go.jp/iken/ruiji/todohuken_r06.html)」「[住民基本台帳に基づく人口、人口動態及び世帯数](https://www.soumu.go.jp/menu_news/s-news/01gyosei02_02000389.html)」

## 数字の作り方

説明書の原本は、文字情報のないスキャン画像の PDF です。複数の文字認識の結果を突き合わせて「目」ごとの数字を読み取り、次の点を確かめています。

- 目ごとに、財源内訳の合計が本年度の額と一致し、「本年度 − 前年度」が比較の欄と一致すること
- 項・款・総額の合計が、本年度・前年度とも一致すること

歳入と歳出では、次のお金の数え方が違います。いずれも歳出の財源内訳では一般財源に入っています。

- 国庫支出金のうち約67億円（物価高騰対応重点支援地方創生臨時交付金）
- 県債のうち約133億円（調整債）
- 繰入金のうち財政調整基金・減債基金・特別会計からの分（合わせて約325億円）

左の列からまん中の列への流れには、差額から推計したものがあります（図の点線）。

## データの更新

```bash
python3 tools/import_local_gov.py <予算ビュー形式の当初予算 JSON>   # 歳入・歳出・目の一覧
python3 tools/build_compare.py                                      # 決算の比較（要 openpyxl）
python3 tools/build_choki.py                                        # 財政指標の推移
python3 tools/build_site.py
python3 tools/check.py
python3 tools/check.py --release
```

手元で見るときは `python3 -m http.server 8000` を実行し、http://localhost:8000 を開きます。

## ライセンス・クレジット

- [local-budget-navi](https://github.com/bakumon-mirai/local-budget-navi) をもとにしています。これは [thunder-19900512/komoro-budget](https://github.com/thunder-19900512/komoro-budget)（Copyright (c) 2026 Yuji Yamada・MIT License）を汎用化したテンプレートです。
- コードのライセンスは [LICENSE](LICENSE) と [NOTICE](NOTICE) を参照してください。`data/` は福岡県・総務省などの公開資料から作成したもので、MIT License の対象外です。
