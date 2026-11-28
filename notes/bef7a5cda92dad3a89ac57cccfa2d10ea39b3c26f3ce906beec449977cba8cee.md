---
title: オープンソースのメンテナーには追加のAIバグレポートではなく修正が必要である
title_original: Maintainers don’t need more AI bug reports. They need fixes.
source: https://github.blog/open-source/maintainers/maintainers-dont-need-more-ai-bug-reports-they-need-fixes/
publisher: GitHub Blog
author:
- '[[Ashley Wolf, Gregg Cochran]]'
published: '2026-11-17'
created: '2026-11-18'
description: AIによる脆弱性検出の高速化に伴い、オープンソースのメンテナーは重複や誤検知を含む膨大なAI生成のセキュリティ警告の処理に苦しんでいる。GitHubとマイクロソフトは、この問題に対処するためCodename
  MDASHパイロットを実施した。マイクロソフトの多モデルエージェント型スキャニングハーネスであるCodename MDASHは、MAI Cyberモデルを用いて6つの広く使われているオープンソースプロジェクトから数千件の潜在的な問題を発見した。GitHub
  Security LabのAIトリアージエージェントが重複を除外して妥当性を検証し、さらにマイクロソフトFORGE Labの研究者がすべての残存する指摘を手動で確認した。その結果、数千件の生データは、検証済みで修正案を伴う99件のプライベートなレポートへと絞り込まれ、メンテナーはGitHubのプライベート脆弱性報告機能を通じてこれを受け取った。既にメンテナーはその半分以上を修正しており、AIツールを利用して新たな脆弱性を指摘する者は、単なる発見ではなく具体的な修正を伴うべきであると強調されている。
tags:
- clippings
- software-development
- オープンソース
- 脆弱性管理
- github
- マイクロソフト
- セキュリティ
canonical_url: https://github.blog/open-source/maintainers/maintainers-dont-need-more-ai-bug-reports-they-need-fixes/
source_language: en
category: cybersecurity
ai_model: gemini-3.5-flash-lite
raw_html_sha256: c7395bde09d0915d5e1cd45a290134fc81b1d3c090881bbed2401b917cf2cf5e
content_sha256: 09dccb51e7a0036a8b351234a0ccfd788dd0b7e442157a02656d2dc540c18663
llm_input_truncated: true
llm_input_max_chars: 20000
article_images:
- image_id: img-1
  url: https://avatars.githubusercontent.com/u/10735907?v=4&s=200
  alt: Ashley Wolf
  after: summary
- image_id: img-2
  url: https://avatars.githubusercontent.com/u/158339470?v=4&s=200
  alt: Gregg Cochran
  after: positioning
---

# オープンソースのメンテナーには追加のAIバグレポートではなく修正が必要である

> [!warning] 要約対象の制限
> 入力上限により、変換後の本文の先頭20,000文字だけを要約しています。
> 記事後半の論点が含まれない場合があります。記事全体の確認には出典URLを参照してください。

> [!abstract] AI要約
> AIによる脆弱性検出の高速化に伴い、オープンソースのメンテナーは重複や誤検知を含む膨大なAI生成のセキュリティ警告の処理に苦しんでいる。GitHubとマイクロソフトは、この問題に対処するため[[Codename MDASH]]パイロットを実施した。マイクロソフトの多モデルエージェント型スキャニングハーネスである[[Codename MDASH]]は、[[MAI Cyber]]モデルを用いて6つの広く使われているオープンソースプロジェクトから数千件の潜在的な問題を発見した。[[GitHub Security Lab]]のAIトリアージエージェントが重複を除外して妥当性を検証し、さらにマイクロソフトFORGE Labの研究者がすべての残存する指摘を手動で確認した。その結果、数千件の生データは、検証済みで修正案を伴う99件のプライベートなレポートへと絞り込まれ、メンテナーはGitHubの[[プライベート脆弱性報告]]機能を通じてこれを受け取った。既にメンテナーはその半分以上を修正しており、AIツールを利用して新たな脆弱性を指摘する者は、単なる発見ではなく具体的な修正を伴うべきであると強調されている。

![Ashley Wolf](<https://avatars.githubusercontent.com/u/10735907?v=4&s=200>)

## 重要ポイント

- AIによる脆弱性スキャンの普及により、オープンソースのメンテナーは重複や誤検知を含む膨大な未確認レポートの処理に追われている。
- GitHubとマイクロソフトは[[Codename MDASH]]パイロットを実施し、数千件の生データから検証済みの99件のプライベートレポートを生成した。
- AIによるトリアージとマイクロソフトFORGE Labの研究者による手動確認を経て、メンテナーには証明書と修正案のみが提供された。
- メンテナーは既に提供された修正案の半数以上を適用しており、AIを用いてプロジェクトを検査する際は指摘だけでなく修正が必要である。

## 検索キーワード

- [[Codename MDASH]]
- [[GitHub Security Lab]]
- [[MAI Cyber]]
- [[プライベート脆弱性報告]]

## 資料の位置づけ

本資料は、オープンソースエコシステムにおけるAI生成脆弱性レポートの氾濫という課題に対し、GitHubとマイクロソフトが共同で実施した「[[Codename MDASH]]」パイロットのプロセスと成果をまとめたものである。単なるスキャン結果の通知ではなく、厳格なトリアージと検証を経て修正案をメンテナーへ提供する仕組みの重要性を示しており、オープンソースのセキュリティ維持に関わる開発者やメンテナーにとって重要な参照資料となる。

![Gregg Cochran](<https://avatars.githubusercontent.com/u/158339470?v=4&s=200>)

---

## 出典情報

- Title: Maintainers don’t need more AI bug reports. They need fixes.
- Publisher/Site: GitHub Blog
- Author: Ashley Wolf, Gregg Cochran
- Published: 2026-11-17
- Clipped: 2026-11-18
- Domain: github.blog
- Original URL: `https://github.blog/open-source/maintainers/maintainers-dont-need-more-ai-bug-reports-they-need-fixes/`
- Original language: en
- Word count: 6105
- AI model: gemini-3.5-flash-lite
