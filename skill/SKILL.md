---
name: claude-muse-bridge
description: Claude Code가 한 개발 일을 밤마다 요약해 GitHub 비공개 저장소에 올리고, Meta Muse가 그걸 읽어 쓴 아침 브리핑(마케팅 인사이트·할 일 제안)을 가져올 때 쓴다. "뮤즈 브리핑", "개발 요약 올려", "뮤즈가 뭐래", 아침 점검.
---

# claude-muse-bridge

흐름: **밤** Claude Code 세션 기록 → `bridge.py digest --push` → 데이터 저장소 `digest/날짜.md` → **새벽** Muse 반복 작업이 읽고 `brief/날짜.md`를 씀 → **아침** `bridge.py brief`로 읽어 사람에게 전한다.

## 처음 한 번 (사람이 할 일)
1. GitHub에 **비공개** 데이터 저장소를 만든다(예: `me/muse-bridge-data`). 이 도구 저장소와 따로 둔다.
2. Muse 설정 → 커넥터 → GitHub 연결(없으면 Muse에 "GitHub 맞춤 커넥터 만들어줘"). 데이터 저장소만 읽고 쓰게 권한을 좁힌다.
3. `muse/MUSE-TASK.md`의 글을 Muse에 붙여 넣어 매일 반복 작업을 건다.
4. PC 예약(Windows 작업 스케줄러·cron)으로 매일 02:00에 `digest --push`를 돌린다. README의 명령을 쓴다.

## Claude가 할 일
- **요약 올리기:** `python bridge.py digest --repo <데이터 저장소 경로> --push [--only 게임이름 ...] [--terms 비공개단어.txt]`
  - 올리기 전 출력 파일을 한 번 읽고, 비밀·개인 정보가 남았으면 올리지 말고 사람에게 알린다.
- **브리핑 읽기:** `python bridge.py brief --repo <데이터 저장소 경로>` → 내용을 사람 말로 짧게 전한다.
  - "할 일 제안"은 사람이 고르기 전에는 실행하지 않는다. 게시·메일·결제는 늘 사람 승인.
  - `brief/`가 비었으면 Muse 대화(또는 메일)에 답이 왔는지 사람에게 묻는다.

## 완료의 정의
1. `digest/오늘.md`가 원격 저장소에 있다(`git log -1`로 확인).
2. 파일에 토큰·키·메일 주소·사용자 이름이 없다(`grep`으로 확인).
3. 다음 날 아침 `brief/오늘.md`가 있다. 없으면 이유(Muse 작업 미실행·권한)를 적는다.

## 지키는 것
- 데이터 저장소는 반드시 비공개.
- 요약에는 세션마다 마지막 보고만 들어간다. 대화 전체·코드·첨부는 보내지 않는다.
- 이 도구는 읽기와 요약만 한다. 게임 저장소는 건드리지 않는다.
