#!/usr/bin/env python3
"""claude-muse-bridge: Claude Code 작업 기록 → GitHub 비공개 저장소 → Meta Muse 아침 브리핑.

명령
  python bridge.py digest  --repo DATA_REPO [--hours 24] [--only 글자 ...] [--extra 파일 ...] [--terms 비공개단어.txt] [--push]
      지난 N시간의 Claude Code 세션마다 마지막 보고를 모아 DATA_REPO/digest/YYYY-MM-DD.md로 쓴다.
      --push 를 주면 git add·commit·push 까지 한다.
  python bridge.py brief   --repo DATA_REPO [--date YYYY-MM-DD]
      git pull 뒤 DATA_REPO/brief/ 의 그날(없으면 가장 최근) 브리핑을 출력한다.

표준 라이브러리만 쓴다. 비밀(토큰·키·메일 주소·사용자 경로)은 지워서 내보낸다.
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys

HOME = os.path.expanduser("~")
PROJECTS = os.path.join(HOME, ".claude", "projects")

# ---------- 지우기 ----------
SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9_\-]{16,}", r"sk-ant-[A-Za-z0-9_\-]{16,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"xox[abprs]-[A-Za-z0-9\-]{10,}", r"AKIA[0-9A-Z]{16}", r"AIza[0-9A-Za-z_\-]{30,}", r"eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    r"(?i)(token|secret|password|passwd|api[_-]?key)\s*[:=]\s*\S+", r"\b[A-Fa-f0-9]{32,}\b",
]
EMAIL = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"


def redact(text, terms=()):
    for p in SECRET_PATTERNS:
        text = re.sub(p, "[지움]", text)
    text = re.sub(EMAIL, "[메일]", text)
    user = os.path.basename(HOME)
    if user:
        text = re.sub(re.escape(user), "[사용자]", text, flags=re.I)
    for t in terms:
        if t:
            text = re.sub(re.escape(t), "[비공개]", text, flags=re.I)
    return text


def load_terms(path):
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


# ---------- 세션 읽기 ----------
def app_titles():
    """Claude 데스크톱 앱이 남긴 세션 기록에서 cliSessionId → (제목, 상태, 나에게 묻는 것). 없으면 빈 dict."""
    roots = []
    for base in (os.environ.get("LOCALAPPDATA", ""), os.path.join(HOME, "Library", "Application Support"), os.path.join(HOME, ".config")):
        if base and os.path.isdir(base):
            roots += glob.glob(os.path.join(base, "Claude*", "**", "claude-code-sessions"), recursive=True)
    out = {}
    for r in roots:
        for f in glob.glob(os.path.join(r, "**", "local_*.json"), recursive=True):
            try:
                d = json.load(open(f, encoding="utf-8"))
            except Exception:
                continue
            if d.get("isArchived"):
                continue
            ps = d.get("postTurnSummary") or {}
            info = {"title": d.get("title") or "", "status": ps.get("status_category") or "", "need": ps.get("needs_action") or "",
                    "scheduled": bool(d.get("scheduledTaskId"))}
            for k in ("cliSessionId", "lastAssistantCliSessionId"):
                if d.get(k):
                    out[d[k]] = info
    return out


def tail_lines(path, max_bytes=4 * 1024 * 1024):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
            f.readline()
        return f.read().decode("utf-8", "replace").splitlines()


def last_report(path):
    """대화 기록 끝에서 마지막 assistant 글과 작업 폴더."""
    text, cwd, n = "", "", 0
    for line in tail_lines(path):
        if '"assistant"' not in line and '"cwd"' not in line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        cwd = d.get("cwd") or cwd
        if d.get("type") != "assistant":
            continue
        n += 1
        for c in (d.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "text" and c.get("text", "").strip():
                text = c["text"].strip()
    return text, cwd, n


def sessions(hours, only, all_=False):
    since = dt.datetime.now().timestamp() - hours * 3600
    titles = app_titles()
    rows = []
    for f in glob.glob(os.path.join(PROJECTS, "*", "*.jsonl")):
        mt = os.path.getmtime(f)
        if mt < since:
            continue
        sid = os.path.splitext(os.path.basename(f))[0]
        info = titles.get(sid, {})
        if info.get("scheduled") or (titles and not info and not all_):
            continue  # 예약 작업, 그리고 앱 기록이 있는데 제목 없는 세션(하위 에이전트·-p 호출)은 뺀다
        text, cwd, n = last_report(f)
        if not text:
            continue
        name = info.get("title") or os.path.basename(cwd.rstrip("\\/")) or os.path.basename(os.path.dirname(f))
        hay = (name + " " + cwd).lower()
        if only and not any(o.lower() in hay for o in only):
            continue
        rows.append({"name": name, "at": dt.datetime.fromtimestamp(mt), "status": info.get("status", ""),
                     "need": info.get("need", ""), "report": text, "turns": n, "project": os.path.basename(cwd.rstrip("\\/"))})
    rows.sort(key=lambda r: r["at"], reverse=True)
    return rows


STATUS_KO = {"completed": "끝남", "blocked": "사람 답 기다림", "review_ready": "확인 기다림"}


def short(t, n):
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    return t if len(t) <= n else t[:n].rstrip() + " …"


def build_digest(rows, extras, terms, hours):
    today = dt.date.today().isoformat()
    out = [f"# 개발 요약 {today}", "",
           f"지난 {hours}시간 동안 Claude Code 세션 {len(rows)}개가 일했어요. 세션마다 마지막 보고를 그대로 줄였어요.",
           "이 파일은 claude-muse-bridge가 자동으로 만들었어요. 비밀·메일·사용자 경로는 지웠어요.", ""]
    for r in rows:
        st = STATUS_KO.get(r["status"], r["status"])
        out.append(f"## {r['name']}")
        meta = [r["at"].strftime("%m-%d %H:%M")] + ([st] if st else []) + ([r["project"]] if r["project"] else [])
        out.append("- " + " · ".join(meta))
        if r["need"]:
            out.append(f"- 사람에게 묻는 것: {short(r['need'], 300)}")
        out += ["", short(r["report"], 1200), ""]
    for p in extras:
        try:
            body = open(p, encoding="utf-8").read()
        except Exception as e:
            body = f"(못 읽음: {e})"
        out += [f"## 첨부: {os.path.basename(p)}", "", short(body, 4000), ""]
    return redact("\n".join(out), terms)


def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, encoding="utf-8")


def cmd_digest(a):
    rows = sessions(a.hours, a.only, a.all)
    md = build_digest(rows, a.extra or [], load_terms(a.terms), a.hours)
    d = os.path.join(a.repo, "digest")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, dt.date.today().isoformat() + ".md")
    open(path, "w", encoding="utf-8", newline="\n").write(md)
    print(f"digest: {path} ({len(rows)} sessions, {len(md)} chars)")
    if a.push:
        git(a.repo, "pull", "--rebase", "--autostash", "-q")
        git(a.repo, "add", os.path.relpath(path, a.repo))
        c = git(a.repo, "commit", "-q", "-m", f"digest {dt.date.today().isoformat()}")
        p = git(a.repo, "push", "-q")
        print("push:", "ok" if p.returncode == 0 else p.stderr.strip()[:300], "" if c.returncode == 0 else "(바뀐 것 없음)")


def cmd_brief(a):
    git(a.repo, "pull", "--rebase", "--autostash", "-q")
    files = sorted(glob.glob(os.path.join(a.repo, "brief", "*.md")))
    want = os.path.join(a.repo, "brief", (a.date or dt.date.today().isoformat()) + ".md")
    path = want if os.path.exists(want) else (files[-1] if files else None)
    if not path:
        print("브리핑이 아직 없어요 (brief/ 폴더가 비었어요).")
        return 1
    print(f"<!-- {os.path.relpath(path, a.repo)} -->")
    print(open(path, encoding="utf-8").read())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("digest")
    d.add_argument("--repo", required=True)
    d.add_argument("--hours", type=int, default=24)
    d.add_argument("--only", nargs="*", default=[], help="세션 제목·폴더에 이 글자가 든 것만")
    d.add_argument("--extra", nargs="*", help="같이 붙일 파일(예: STATUS.md)")
    d.add_argument("--terms", help="지울 비공개 단어 목록(한 줄에 하나)")
    d.add_argument("--push", action="store_true")
    d.add_argument("--all", action="store_true", help="앱 제목이 없는 세션도 넣기")
    b = sub.add_parser("brief")
    b.add_argument("--repo", required=True)
    b.add_argument("--date")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return {"digest": cmd_digest, "brief": cmd_brief}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main() or 0)
