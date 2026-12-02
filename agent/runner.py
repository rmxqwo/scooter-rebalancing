#!/usr/bin/env python3
"""Один скрипт вместо оркестратора.

Задачи — markdown-файлы в tasks/todo/. Скрипт берёт их по одной, кладёт каждую в
отдельный git-worktree, запускает агента (или готовую команду), проверяет `done`,
коммитит ветку task/<id> и переносит файл в tasks/done или tasks/failed.

    python3 runner.py --check                 # проверить окружение
    python3 runner.py --mode local --parallel 3
    python3 runner.py --mode git --name nikita
    python3 runner.py --mode git --only blender

Только стандартная библиотека. macOS и Linux.
"""

import argparse
import glob
import os
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = ROOT
TASKS = os.path.join(ROOT, "tasks")
TASKS_REL = "tasks"
WT_ROOT = os.path.join(os.path.dirname(REPO), "agent-wt")
LOGS = os.path.join(os.path.dirname(REPO), "agent-logs")
AGENT_CMD = ""
TIMEOUT = 5400
DONE_TIMEOUT = 900
HAS_REMOTE = False
HAS_BLENDER = False
BLENDER = ""
BASE_BRANCH = "main"
LOG = ""
WT_LOCK = threading.Lock()

AGENT_DEFAULT = (
    'dsh --profile headless --permission-mode workspace-write '
    '--approval-policy never "$(cat "$TASK_FILE")"'
)


# ------------------------------------------------------------------ задачи


def find_repo(start):
    """Ближайший каталог выше по дереву, где лежит .git."""
    current = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(current, ".git")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.abspath(start)
        current = parent


def parse_task(path):
    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    meta, body = {}, raw
    if raw.startswith("---"):
        end = raw.find("\n---", 3)
        if end != -1:
            for line in raw[3:end].strip("\n").splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip().lower()] = value.strip()
            body = raw[end + 4:].lstrip("\n")
    name = os.path.splitext(os.path.basename(path))[0]
    return {
        "id": name,
        "path": path,
        "title": meta.get("title") or name,
        "paths": meta.get("paths", ""),
        "done": meta.get("done", ""),
        "kind": (meta.get("kind") or "agent").lower(),
        "cmd": meta.get("cmd", ""),
        "artifact": meta.get("artifact", ""),
        "requires": meta.get("requires", ""),
        "priority": int(meta.get("priority") or 0),
        "prompt": body.strip() or meta.get("title", name),
    }


def slug(text):
    clean = re.sub(r"[^a-zA-Z0-9_.-]+", "-", text).strip("-")
    return clean or uuid.uuid4().hex[:6]


def requirements(task):
    return [r.strip() for r in task["requires"].split(",") if r.strip()]


def eligible(task, only):
    req = requirements(task)
    if only and only not in req:
        return False
    for item in req:
        if item == "blender" and not HAS_BLENDER:
            return False
        if item not in ("blender",):
            return False
    return True


def todo_tasks(only):
    paths = glob.glob(os.path.join(TASKS, "todo", "*.md"))
    tasks = [parse_task(p) for p in paths]
    tasks = [t for t in tasks if eligible(t, only)]
    tasks.sort(key=lambda t: (-t["priority"], t["id"]))
    return tasks


# ------------------------------------------------------------------- shell


def run(cmd, cwd, timeout, log_path, extra_env=None):
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    if extra_env:
        env.update(extra_env)
    with open(log_path, "ab") as log_file:
        log_file.write(f"\n$ {cmd}\n".encode())
        log_file.flush()
        proc = subprocess.Popen(
            ["/bin/bash", "-c", cmd],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=env,
        )
        try:
            return proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            log_file.write(b"\n!! timeout, killing process group\n")
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            return 124


def git(args, cwd=None, timeout=120, log_path=None):
    log_path = log_path or LOG
    return run(f"git {args}", cwd or REPO, timeout, log_path)


def tail(path, limit=1500):
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - limit))
            return fh.read().decode(errors="replace")
    except OSError:
        return ""


# ------------------------------------------------------------------ работа


def make_worktree(task, base):
    worktree = os.path.join(WT_ROOT, slug(task["id"]))
    branch = f"task/{slug(task['id'])}"
    with WT_LOCK:
        if os.path.exists(worktree):
            git(f"worktree remove --force {shlex.quote(worktree)}", REPO, 120)
            shutil.rmtree(worktree, ignore_errors=True)
        git("worktree prune", REPO, 60)
        code = git(
            f"worktree add -B {shlex.quote(branch)} {shlex.quote(worktree)} {shlex.quote(base)}",
            REPO,
            180,
        )
    if code != 0:
        raise RuntimeError(f"git worktree add failed for {task['id']}")
    return worktree, branch


def build_prompt(task, worktree, branch):
    paths = task["paths"] or "только файлы, которые нужны для задачи"
    done = task["done"] or "(нет команды, просто закоммить результат)"
    rules = ""
    rules_rel = os.path.join(os.path.dirname(TASKS_REL), "WORKER.md")
    if os.path.exists(os.path.join(worktree, rules_rel)):
        rules = f"Сначала прочитай {rules_rel} — это твои правила.\n\n"
    return f"""{rules}Ты — автономный исполнитель. Работай в каталоге: {worktree}
Ветка: {branch}

ЗАДАЧА {task['id']}: {task['title']}

{task['prompt']}

ПРАВИЛА
- Меняй только: {paths}. Остальное — чужая зона.
- Не трогай tasks/, .git, не делай merge/rebase, не меняй remote.
- Готово, когда команда `{done}` завершается с кодом 0.
- В конце: git add -A && git commit -m "<что сделано>".
"""


def process(task, base):
    log_path = os.path.join(LOGS, f"{slug(task['id'])}.log")
    open(log_path, "w").close()
    worktree, branch = make_worktree(task, base)
    prompt_file = os.path.join(LOGS, f"{slug(task['id'])}.task.md")
    with open(prompt_file, "w", encoding="utf-8") as fh:
        fh.write(build_prompt(task, worktree, branch))
    env = {
        "TASK_ID": task["id"],
        "TASK_FILE": prompt_file,
        "TASK_TITLE": task["title"],
        "BLENDER": BLENDER,
        "REPO": REPO,
    }

    if task["kind"] == "cmd":
        if not task["cmd"]:
            return {"ok": False, "log": log_path, "branch": branch, "note": "kind=cmd без cmd"}
        cmd = task["cmd"]
    else:
        if not AGENT_CMD:
            return {"ok": False, "log": log_path, "branch": branch,
                    "note": "не найден агент: поставьте dsh или задайте AGENT_CMD"}
        cmd = AGENT_CMD

    started = time.time()
    code = run(cmd, worktree, TIMEOUT, log_path, env)

    done_ok = True
    if task["done"]:
        done_ok = run(task["done"], worktree, DONE_TIMEOUT, log_path, env) == 0

    artifact_ok = True
    if task["artifact"]:
        path = os.path.join(worktree, task["artifact"])
        artifact_ok = os.path.exists(path) and os.path.getsize(path) > 0

    git("add -A", worktree, 120, log_path)
    dirty = subprocess.run(
        ["git", "status", "--porcelain"], cwd=worktree, capture_output=True, text=True
    ).stdout.strip()
    if dirty:
        message = f"{task['id']}: {task['title']}"
        git(
            f"-c user.name=agent -c user.email=agent@local commit -m {shlex.quote(message)}",
            worktree,
            120,
            log_path,
        )

    push_ok = True
    if HAS_REMOTE:
        ref = "HEAD:refs/heads/" + branch
        push_ok = git(f"push --force origin {shlex.quote(ref)}", worktree, 300, log_path) == 0

    ok = code == 0 and done_ok and artifact_ok and push_ok
    note = f"agent={code} done={done_ok} artifact={artifact_ok} push={push_ok}"
    if not ok:
        note += "\n" + tail(log_path)
    return {
        "ok": ok,
        "log": log_path,
        "branch": branch,
        "worktree": worktree,
        "note": note,
        "seconds": int(time.time() - started),
    }


def cleanup(worktree):
    with WT_LOCK:
        git(f"worktree remove --force {shlex.quote(worktree)}", REPO, 120)
        shutil.rmtree(worktree, ignore_errors=True)


def fail_note(path, result):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"\n\n---\nFAILED {time.strftime('%Y-%m-%d %H:%M')} на {os.uname().nodename}\n")
        fh.write(f"{result['note']}\n")


def report(task, result):
    mark = "OK  " if result["ok"] else "FAIL"
    print(f"[{mark}] {task['id']:<24} {result.get('seconds', 0):>4}s  {task['title']}", flush=True)
    if not result["ok"]:
        print(f"       лог: {result['log']}", flush=True)


# ------------------------------------------------------------------- режимы


def run_local(parallel, only):
    tasks = todo_tasks(only)
    if not tasks:
        print("Нет задач в tasks/todo. Добавьте *.md и запустите снова.")
        return
    parallel = max(1, min(parallel, len(tasks)))
    print(f"Задач: {len(tasks)}, параллельно: {parallel}")
    base = "HEAD"
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        futures = {pool.submit(process, task, base): task for task in tasks}
        for future in as_completed(futures):
            task = futures[future]
            try:
                result = future.result()
            except Exception as exc:  # noqa: BLE001
                result = {"ok": False, "log": "", "note": f"runner error: {exc}", "seconds": 0}
            report(task, result)
            if result.get("worktree"):
                if result["ok"]:
                    cleanup(result["worktree"])
            name = os.path.basename(task["path"])
            target = os.path.join(TASKS, "done" if result["ok"] else "failed", name)
            if not result["ok"] and os.path.exists(task["path"]):
                fail_note(task["path"], result)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(task["path"], target)


def git_fetch_merge(log_path):
    git("fetch -q origin", REPO, 180, log_path)
    return git(f"merge --ff-only origin/{BASE_BRANCH}", REPO, 120, log_path)


def claim(worker, only):
    """Взять первую подходящую задачу через git mv + push. Возвращает (path, base)."""
    empty = 0
    for _ in range(40):
        if git_fetch_merge(LOG) != 0:
            time.sleep(2)
            continue
        tasks = todo_tasks(only)
        if not tasks:
            empty += 1
            if empty >= 3:
                return None
            time.sleep(2)
            continue
        empty = 0
        task = tasks[0]
        base = subprocess.run(
            ["git", "rev-parse", f"origin/{BASE_BRANCH}"], cwd=REPO, capture_output=True, text=True
        ).stdout.strip()
        src = os.path.relpath(task["path"], REPO)
        dst = os.path.join(TASKS_REL, "doing", f"{slug(worker)}-{os.path.basename(task['path'])}")
        if git(f"mv {shlex.quote(src)} {shlex.quote(dst)}", REPO, 60) != 0:
            git(f"reset --hard origin/{BASE_BRANCH}", REPO, 60)
            time.sleep(1 + random.random())
            continue
        commit = git(
            f"-c user.name={shlex.quote(worker)} -c user.email=agent@local "
            f"commit -m {shlex.quote('claim ' + task['id'])}",
            REPO,
            60,
        )
        if commit != 0:
            git(f"reset --hard origin/{BASE_BRANCH}", REPO, 60)
            time.sleep(1 + random.random())
            continue
        if git(f"push -q origin {BASE_BRANCH}", REPO, 180) == 0:
            claimed = os.path.join(REPO, dst)
            task["path"] = claimed
            return claimed, base, task
        git(f"reset --hard origin/{BASE_BRANCH}", REPO, 60)
        time.sleep(1 + random.random())
    return None


def finish_claim(claimed_path, task, result, worker):
    """Перенести файл задачи в done/failed и запушить. Устойчиво к гонкам."""
    ok = result["ok"]
    prefix = f"{slug(worker)}-"
    name = os.path.basename(task["path"])
    if name.startswith(prefix):
        name = name[len(prefix):]
    src_rel = os.path.relpath(claimed_path, REPO)

    for _ in range(6):
        git("fetch -q origin", REPO, 120)
        git(f"reset --hard origin/{BASE_BRANCH}", REPO, 60)
        src_abs = os.path.join(REPO, src_rel)
        if not os.path.exists(src_abs):
            return  # уже перенесено кем-то
        target_dir = "done" if ok else "failed"
        target_rel = os.path.join(TASKS_REL, target_dir, name)
        if os.path.exists(os.path.join(REPO, target_rel)):
            stem, ext = os.path.splitext(name)
            target_rel = os.path.join(TASKS_REL, target_dir, f"{stem}-{uuid.uuid4().hex[:4]}{ext}")
        if not ok:
            fail_note(src_abs, result)
        if git(f"mv {shlex.quote(src_rel)} {shlex.quote(target_rel)}", REPO, 60) != 0:
            time.sleep(1 + random.random())
            continue
        commit = git(
            f"-c user.name={shlex.quote(worker)} -c user.email=agent@local "
            f"commit -a -m {shlex.quote(('done ' if ok else 'fail ') + task['id'])}",
            REPO,
            60,
        )
        if commit != 0:
            time.sleep(1 + random.random())
            continue
        if git(f"push -q origin {BASE_BRANCH}", REPO, 180) == 0:
            return
        time.sleep(1 + random.random())
    print("       не удалось зафиксировать результат в git, файл остался в tasks/doing", flush=True)


def run_git(worker, only, watch=False):
    print(f"Режим 5 маков. Имя: {worker}. Остановка: Ctrl-C.")
    while True:
        try:
            claimed = claim(worker, only)
            if claimed is None:
                if not watch:
                    print("Очередь пуста, выхожу.")
                    return
                print("Очередь пуста, жду 60 с (Ctrl-C — выход).", flush=True)
                for _ in range(60):
                    time.sleep(1)
                continue
            path, base, task = claimed
            result = process(task, base)
            report(task, result)
            finish_claim(path, task, result, worker)
            if result["ok"] and result.get("worktree"):
                cleanup(result["worktree"])
        except KeyboardInterrupt:
            print("\nОстановлено.")
            return


# -------------------------------------------------------------------- setup


def find_blender():
    for candidate in (
        "/Applications/Blender.app/Contents/MacOS/Blender",
        shutil.which("blender"),
    ):
        if candidate and os.path.exists(candidate):
            return candidate
    return ""


def detect_agent():
    if os.environ.get("AGENT_CMD"):
        return os.environ["AGENT_CMD"]
    if shutil.which("dsh"):
        return AGENT_DEFAULT
    if shutil.which("claude"):
        return (
            'claude -p --permission-mode acceptEdits '
            '--allowedTools "Bash,Read,Write,Edit,Glob,Grep" "$(cat "$TASK_FILE")"'
        )
    if shutil.which("codex"):
        return 'codex exec --full-auto "$(cat "$TASK_FILE")"'
    return ""


def setup():
    global REPO, TASKS, WT_ROOT, LOGS, AGENT_CMD, HAS_REMOTE, HAS_BLENDER, BLENDER, LOG
    REPO = os.path.abspath(os.environ.get("REPO") or find_repo(ROOT))
    TASKS = os.path.abspath(os.environ.get("TASKS") or os.path.join(ROOT, "tasks"))
    WT_ROOT = os.path.abspath(os.environ.get("WT_ROOT", os.path.join(os.path.dirname(REPO), "agent-wt")))
    LOGS = os.path.abspath(os.environ.get("AGENT_LOGS", os.path.join(os.path.dirname(REPO), "agent-logs")))
    LOG = os.path.join(LOGS, "runner.log")
    global TASKS_REL
    TASKS_REL = os.path.relpath(TASKS, REPO)
    os.makedirs(LOGS, exist_ok=True)
    os.makedirs(WT_ROOT, exist_ok=True)
    for name in ("todo", "doing", "done", "failed"):
        os.makedirs(os.path.join(TASKS, name), exist_ok=True)
    AGENT_CMD = os.environ.get("AGENT_CMD") or detect_agent()
    HAS_REMOTE = subprocess.run(
        ["git", "remote", "get-url", "origin"], cwd=REPO, capture_output=True
    ).returncode == 0
    global BASE_BRANCH
    BASE_BRANCH = "main"
    if HAS_REMOTE:
        head = subprocess.run(
            ["git", "symbolic-ref", "refs/remotes/origin/HEAD"],
            cwd=REPO, capture_output=True, text=True,
        ).stdout.strip()
        if head.startswith("refs/remotes/origin/"):
            BASE_BRANCH = head.rsplit("/", 1)[-1]
    BLENDER = find_blender()
    HAS_BLENDER = bool(BLENDER)


def requeue(worker):
    """Вернуть все задачи из doing/ в todo/ (только если никто не работает)."""
    paths = sorted(glob.glob(os.path.join(TASKS, "doing", "*.md")))
    if not paths:
        print("doing/ пуст")
        return
    for path in paths:
        name = os.path.basename(path)
        prefix = f"{slug(worker)}-"
        if name.startswith(prefix):
            name = name[len(prefix):]
        target = os.path.join(TASKS, "todo", name)
        git(f"mv {shlex.quote(os.path.relpath(path, REPO))} "
            f"{shlex.quote(os.path.relpath(target, REPO))}", REPO, 60)
        print(f"вернул: {name}")
    git(f"-c user.name={shlex.quote(worker)} -c user.email=agent@local "
        f"commit -m {shlex.quote('requeue')}", REPO, 60)
    if HAS_REMOTE and git("push -q origin " + BASE_BRANCH, REPO, 180) != 0:
        print("не удалось запушить, коммит остался локально")


def check():
    print(f"python : {sys.version.split()[0]}")
    print(f"git    : {subprocess.run(['git', '--version'], capture_output=True, text=True).stdout.strip()}")
    print(f"repo   : {REPO}")
    print(f"remote : {'да' if HAS_REMOTE else 'НЕТ (сработает только режим local)'}")
    print(f"blender: {BLENDER or 'не найден'}")
    print(f"агент  : {AGENT_CMD or 'НЕ НАЙДЕН — поставьте dsh или задайте AGENT_CMD'}")
    counts = {}
    for name in ("todo", "doing", "done", "failed"):
        counts[name] = len(glob.glob(os.path.join(TASKS, name, "*.md")))
    print(f"задачи : {counts}  ({TASKS})")
    print(f"логи   : {LOGS}")


def main():
    parser = argparse.ArgumentParser(description="простой запускатель агентов по задачам")
    parser.add_argument("--mode", choices=["local", "git"], default="local")
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--name", default=os.environ.get("USER", "agent"))
    parser.add_argument("--only", default="")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--requeue", action="store_true")
    parser.add_argument("--watch", action="store_true", help="не выходить, когда очередь пуста")
    parser.add_argument("--timeout", type=int, default=5400)
    args = parser.parse_args()

    setup()
    global TIMEOUT
    TIMEOUT = args.timeout

    if args.check:
        check()
        return
    if args.requeue:
        requeue(args.name)
        return
    if not os.path.isdir(os.path.join(REPO, ".git")):
        sys.exit(f"{REPO} не git-репозиторий. Положите runner.py в корень проекта.")
    if args.mode == "git" and not HAS_REMOTE:
        sys.exit("--mode git требует remote origin. Сначала настройте GitLab.")

    print(f"Репозиторий: {REPO}")
    print(f"Агент: {AGENT_CMD.split()[0] if AGENT_CMD else 'нет'}")
    if args.mode == "local":
        run_local(args.parallel, args.only)
    else:
        run_git(args.name, args.only, watch=args.watch)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nОстановлено.")
