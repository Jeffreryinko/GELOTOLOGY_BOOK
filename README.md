# 웃음학 (GELOTOLOGY BOOK)

사람은 왜, 무엇에, 어떻게 웃는가 — 12권 180장.

- 사이트: https://jeffreryinko.github.io/GELOTOLOGY_BOOK/
- 책 모드(오닉스 7인치 전자잉크 · 갤럭시 폴드6 펼침/접힘): `/book/`
- 연구 자료실(원 설계 구글 시트 「웃음학」 24개 탭): `/lab/`

## 구조

- `data/sheets.json` — 구글 시트 「웃음학」 내보내기 원본
- `content/chapters/Vxx-Cyy.md` — 장 원고. `=== 원본`, `=== 읽기모드`, `=== 핵심`, `=== 참고` 네 구획
- `content/volumes.json` — 권 소개
- `book/` — 책 모드 리더 (페이지 넘김, 기기 프리셋)
- `tools/build.py` — 정적 사이트 생성기 → `site/`
- `.github/workflows/pages.yml` — main에 푸시하면 빌드 후 GitHub Pages 배포

## 로컬 빌드

```
pip install markdown
python tools/build.py
python -m http.server -d site
```
