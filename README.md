# claude-muse-bridge

**Claude Code가 밤새 한 개발 일 → GitHub → Meta Muse가 아침에 마케팅 브리핑.**

게임·앱을 Claude Code로 만들면서 홍보와 운영은 Muse에 맡기고 싶을 때 쓰는 작은 다리예요. 실시간이 아니라 하루 한 번 돌아요.

```
밤 02:00   PC: bridge.py digest --push   →  비공개 저장소 digest/2026-12-15.md
새벽 06:30 Muse 반복 작업: digest 읽기    →  brief/2026-12-15.md (인사이트·할 일 제안)
아침       Claude: bridge.py brief        →  사람에게 전달, 고른 것만 실행
```

- 파이썬 표준 라이브러리만 써요. 설치할 것 없음.
- Claude Code 대화 기록(`~/.claude/projects`)에서 세션마다 **마지막 보고만** 뽑아요. Claude 데스크톱 앱 기록이 있으면 세션 제목과 "사람 답 기다림"도 붙여요.
- 토큰·API 키·메일 주소·사용자 이름은 지워서 내보내요. `--terms`로 지울 단어를 더 줄 수 있어요.

## 준비

1. **데이터 저장소**: GitHub에 비공개 저장소를 하나 만들고 PC에 clone 해요. 이 도구 저장소와 따로 둬요.
   ```
   gh repo create me/muse-bridge-data --private --clone
   ```
2. **Muse 연결**: Muse 설정 → 커넥터 → GitHub. 목록에 없으면 Muse에 "GitHub 맞춤 커넥터 만들어줘"라고 해요([Meta 도움말: 커넥터](https://www.meta.com/help/superintelligence/1687253048996149/)). 권한은 데이터 저장소 하나로 좁혀요.
3. **Muse 반복 작업**: [`muse/MUSE-TASK.md`](muse/MUSE-TASK.md)의 글을 Muse에 붙여 넣어요([Meta 도움말: 예약된 작업](https://www.meta.com/help/superintelligence/1484325780075655/)).
4. **PC 예약**: 매일 02:00에 요약을 올려요.
   - Windows
     ```
     schtasks /Create /TN claude-muse-digest /SC DAILY /ST 02:00 /TR "python C:\path\bridge.py digest --repo C:\path\muse-bridge-data --push"
     ```
   - macOS·Linux (crontab)
     ```
     0 2 * * * python3 /path/bridge.py digest --repo /path/muse-bridge-data --push
     ```
5. **Claude Code 스킬**(선택): `skill/` 폴더를 `~/.claude/skills/claude-muse-bridge/`로 복사하면 "뮤즈 브리핑 보여 줘"로 불러요.

## 명령

| 명령 | 하는 일 |
|---|---|
| `python bridge.py digest --repo DIR [--hours 24] [--only 글자 ...] [--extra 파일 ...] [--terms 파일] [--push] [--all]` | 요약 파일 만들기(`--push`면 커밋·푸시) |
| `python bridge.py brief --repo DIR [--date YYYY-MM-DD]` | pull 뒤 그날(없으면 최근) 브리핑 출력 |

- `--only 탐라 LoLike`: 제목·폴더에 이 글자가 든 세션만.
- `--extra STATUS.md`: 상태 파일을 같이 붙여요.
- `--all`: 앱 제목이 없는 세션(하위 에이전트 등)도 넣어요.

## 주의

- Muse의 GitHub 커넥터는 쓰기 권한에 "요청하기/거부"만 있어요(2026-12 확인). brief/ 저장은 매번 승인 카드가 떠요. 카드 없이 받으려면 MUSE-TASK 3단계를 "이 대화에 보내기"만 남기거나, 내 서버의 받는 주소(HTTPS POST)로 보내게 바꿔요.
- 데이터 저장소는 **반드시 비공개**. 요약에는 개발 중인 내용이 들어가요.
- Muse가 GitHub에 쓸 수 없으면, 브리핑은 Muse 대화에 메시지로 와요(MUSE-TASK 3번).
- Muse는 게시·메일·결제를 하지 않고 제안만 하도록 지시돼 있어요.

## 만든 곳

[ORN Studio](https://ornstudio.github.io/)가 게임 개발(Claude Code)과 마케팅(Muse)을 나누려고 만들었어요. MIT 라이선스.

---

### English (short)

Nightly: summarize each Claude Code session's last report (secrets redacted) into a **private** GitHub repo → a Meta Muse daily recurring task reads it and writes a marketing brief to `brief/` → Claude reads it back in the morning. Stdlib Python only. See the commands table above.
