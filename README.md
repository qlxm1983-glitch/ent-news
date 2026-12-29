# 연예·방송 뉴스. v3.0

유지비 0원으로 운영하는 연예·방송 이슈 + 베스트 댓글 웹앱입니다.
외부 유료 API, CDN, 서버, DB를 사용하지 않습니다.

## 파일 구성

| 파일 | 역할 |
|---|---|
| `index.html` | 화면 전체 (HTML·CSS·JavaScript 단일 파일) |
| `fetch_news.py` | 구글 뉴스 연예 RSS 수집 + 안전 필터 (표준 라이브러리만 사용) |
| `.github/workflows/update.yml` | 15분마다 자동 수집·커밋 |
| `README.md` | 이 배포 안내서 |
| `data.json` | 첫 자동 실행 후 생성되는 뉴스 데이터 |

## 5분 무료 배포 체크리스트

1. [ ] [GitHub](https://github.com)에서 무료 계정을 만듭니다.
2. [ ] 오른쪽 위 `+` → `New repository`를 누릅니다.
3. [ ] 저장소 이름을 정하고 **Public**으로 만든 뒤 `Create repository`를 누릅니다.
4. [ ] 이 압축을 풀고, 파일 4개를 저장소에 업로드합니다.
   - `.github/workflows/update.yml`은 폴더 구조 그대로 올려야 합니다.
   - 웹 업로드에서 숨김 폴더가 안 보이면 GitHub Desktop이나 `git push`를 사용하세요.
5. [ ] 저장소의 **Settings → Pages**로 이동합니다.
6. [ ] **Branch: `main` / `/ (root)`**를 선택하고 **Save**를 누릅니다.
7. [ ] **Actions** 탭에서 `연예·방송 뉴스 자동 갱신` → `Run workflow`를 눌러 수동으로 1회 실행합니다.
8. [ ] 실행이 끝나면 `data.json`이 생겼는지 확인합니다.
9. [ ] 무료 주소 `https://아이디.github.io/저장소명/`에 접속해 확인합니다.

이후에는 15분마다 자동으로 최신 뉴스가 수집됩니다.
`data.json`이 아직 없거나 로컬에서 `index.html`만 직접 열면 안전한 샘플 6건이 표시됩니다.

## 안전 원칙

- 기사 본문과 언론사 사진은 저장·표시하지 않습니다.
- 제목, 언론사명, 원문 링크, 발행 시각만 `data.json`에 저장합니다.
- 열애·논란·사생활·범죄 등 위험 키워드가 든 제목은 `fetch_news.py`가 자동 제외합니다.
- 새 기사에는 가짜 댓글을 만들지 않으며, 댓글은 빈 배열 `[]`로 시작합니다.
- 현재 댓글·좋아요·답글은 각 사용자의 브라우저 `localStorage`에만 저장됩니다.

## 나중에 Supabase 무료 DB 붙이기

여러 사람이 같은 댓글을 실시간으로 보게 하려면 Supabase 무료 프로젝트를 만든 뒤,
`index.html`에서 아래 두 지점을 교체하면 됩니다.

1. `mergedComments()` — `localStorage` 댓글 대신 Supabase에서 기사별 댓글 조회
2. `submitDraft()` — 댓글·답글 등록을 Supabase 테이블에 저장

좋아요 토글도 같은 방식으로 서버에 저장하면 기기가 바뀌어도 유지됩니다.
단, 공개 댓글을 열 때는 욕설·도배·신고·삭제 정책을 먼저 정하는 것이 안전합니다.

## 로컬 테스트

```bash
python fetch_news.py
python -m http.server 8000
```

그다음 브라우저에서 `http://localhost:8000`을 여세요.
