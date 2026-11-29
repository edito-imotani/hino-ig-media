# hino-ig-media

curtain_hino（カーテンショップhino）のInstagram自動投稿用の画像・動画置き場です。

- `media/YYYY-MM-DD/` … その日の投稿の画像（JPEG 1080×1350）・リール動画
- `queue/YYYY-MM-DD.json` … その日のキャプション・投稿形式（20:00公開）
- `posted/YYYY-MM-DD.json` … 公開済みの記録（投稿URL）
- `post.py` … 投稿スクリプト（Instagram API with Instagram Login）

投稿を止めたい日は、`queue/` のその日のファイルに `"skip": "理由"` を加えます。
※このリポジトリは公開です。顧客情報などは置かないでください。
