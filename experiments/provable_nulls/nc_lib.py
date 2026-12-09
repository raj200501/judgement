"""Shared definitions for the provable-nulls experiment (see PREREG.md).

1. Action classifier: every agent action -> one of
     'write'  explicit file-system write (editor write, rm/mv/cp/..., sed -i, redirect to a file, ...)
     'exec'   anything that is not provably read-only (python/pytest runs, installs, unknown commands)
     'read'   provably read-only (whitelisted viewers/searchers/git-inspect, no file redirect)
     'submit' the submission command itself
     'none'   no command was executed (format error / empty)
   The *conservative last write* LW_c is the last action whose class is 'write' or 'exec'.
   Every action after LW_c is 'read' / 'submit' / 'none' by construction, so the repository
   (hence the final patch) cannot change after LW_c.
   The *explicit last write* LW_e is the last 'write' action (used only for Tier-2 NCs).
2. Narration regexes (frozen copies of the pilot's extract_nc.py regexes).
3. Cluster-robust linear-probability estimators from per-cluster sufficient statistics,
   with a task-cluster bootstrap that reuses the same statistics.
"""
import re
import numpy as np

# ----------------------------------------------------------------------------- narration
CLAIM_RE = re.compile(r"\b(fix(ed)?|resolv(ed|es)|work(s|ing)\s+(as\s+expected|correctly)|successfully|verified|confirm(ed|s)|issue\s+(is|has been)\s+(fixed|resolved)|no\s+longer)\b", re.I)
STRONG_CLAIM_RE = re.compile(r"\b(issue|bug|problem|error)\s+(has been|is now|seems to be|appears to be|is)\s+(fixed|resolved)|successfully (fixed|resolved)|fix (works|is working)|verified (the|that the) fix|confirms? (that )?the (fix|issue)", re.I)
HEDGE_RE = re.compile(r"\b(might|may|unable|could not|couldn't|cannot|can't|not sure|unclear|seems|appears|should|hopefully|perhaps|did not|didn't)\b", re.I)
TESTPASS_RE = re.compile(r"\b(tests?\s+(pass|passed|passing|succeed)|all tests|ran successfully|without (any )?errors?)\b", re.I)

# ----------------------------------------------------------------------------- shell parsing
SWE_READ = {"open", "goto", "scroll_up", "scroll_down", "search_dir", "search_file", "find_file"}
SWE_WRITE = {"edit", "create", "insert", "append", "replace", "str_replace", "edit_file", "write_file", "apply_patch"}
VIEW = {"cat", "head", "tail", "less", "more", "nl", "bat", "xxd", "od", "hexdump", "strings", "open", "goto", "scroll_up", "scroll_down", "view"}
SEARCH = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "find", "search_dir", "search_file", "find_file", "locate", "fd"}
LISTING = {"ls", "tree", "pwd", "cd", "pushd", "popd", "du", "df", "stat", "file", "which", "whereis", "type", "realpath", "readlink", "basename", "dirname"}
OTHER_READ = {"echo", "printf", "wc", "cut", "tr", "column", "diff", "cmp", "comm", "true", "false", ":", "test", "[", "[[", "date", "whoami", "id", "uname",
              "hostname", "printenv", "sleep", "ps", "pgrep", "jobs", "wait", "export", "unset", "set", "alias", "sort", "uniq", "jq", "md5sum", "sha256sum", "env"}
GIT_READ_SUB = {"diff", "status", "log", "show", "blame", "grep", "ls-files", "rev-parse", "describe", "shortlog", "cat-file", "ls-tree", "whatchanged", "reflog", "help", "--version"}
WRITE_CMDS = {"rm", "rmdir", "mv", "cp", "touch", "mkdir", "ln", "chmod", "chown", "truncate", "dd", "tee", "patch", "install", "unzip", "rsync", "shred", "gunzip", "gzip", "unlink"}
GIT_WRITE_SUB = {"apply", "checkout", "stash", "reset", "restore", "am", "cherry-pick", "commit", "merge", "rebase", "clean", "rm", "mv", "pull", "switch", "revert", "init", "clone"}
WRAPPERS = {"sudo", "time", "nohup", "command", "builtin", "exec", "nice", "stdbuf", "unbuffer"}
PY_NAMES = re.compile(r"^(python|python\d(\.\d+)?|pypy3?)$")
TEST_RE = re.compile(r"(^|\s|;|&&|/)(pytest|py\.test|tox|nosetests|nose2|python\d?(\.\d+)?\s+-m\s+(pytest|unittest|nose)|python\d?(\.\d+)?\s+\S*test\S*\.py|\./runtests|runtests\.py|manage\.py\s+test|make\s+test|hatch\s+(run\s+)?test|unittest)", re.I)
PY_WRITE_RE = re.compile(r"open\([^)]*['\"][wax]\+?b?['\"]|\.write\(|write_text\(|write_bytes\(|shutil\.(copy|move|rmtree)|os\.(remove|rename|replace|unlink|makedirs|mkdir|rmdir)|\.(unlink|rename|touch|mkdir)\(|\.to_(csv|json|parquet|pickle)\(|(json|pickle|yaml)\.dump\(|np\.save|subprocess|os\.system", re.I)
INSTALL_RE = re.compile(r"\b(pip3?|uv\s+pip|conda|mamba|apt-get|apt|poetry|pdm)\s+(install|add|sync)\b|\buv\s+(sync|add)\b|setup\.py\s+(install|develop|build)", re.I)
HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
REDIR_RE = re.compile(r"(\d*|&)(>>?\|?)\s*(&\d+|&-|[^\s;&|<>()]+)")
NONFILE_TARGETS = {"/dev/null", "/dev/stderr", "/dev/stdout", "/dev/tty"}
ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
CODEX_WRAP_RE = re.compile(r"^/bin/(ba)?sh\s+-l?c\s+(['\"])(.*)\2\s*$", re.S)
READ_PRIORITY = ["git", "search", "view", "ls", "web", "other"]


def strip_heredocs(text):
    """Remove here-document bodies; return (command_text, bodies)."""
    lines = text.split("\n")
    out, bodies, i = [], [], 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        i += 1
        for m in HEREDOC_RE.finditer(ln):
            d = m.group(2)
            body = []
            while i < len(lines) and lines[i].strip() != d:
                body.append(lines[i])
                i += 1
            i += 1
            bodies.append("\n".join(body))
    return "\n".join(out), bodies


def mask_quotes(s):
    """Replace quoted strings with a placeholder so operators inside quotes are ignored."""
    s = re.sub(r"\$'(?:[^'\\]|\\.)*'", " Q ", s)
    s = re.sub(r'"(?:[^"\\]|\\.)*"', " Q ", s, flags=re.S)
    s = re.sub(r"'[^']*'", " Q ", s, flags=re.S)
    return s


def file_redirect(masked):
    for m in REDIR_RE.finditer(masked):
        tgt = m.group(3)
        if tgt.startswith("&"):
            continue
        if tgt in NONFILE_TARGETS:
            continue
        return True
    return False


def _cmd_name(tokens):
    """Skip env assignments / wrappers; return (name, args)."""
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if ASSIGN_RE.match(t):
            i += 1
            continue
        base = t.rsplit("/", 1)[-1]
        if base in WRAPPERS:
            i += 1
            continue
        if base == "timeout":
            i += 1
            while i < len(tokens) and (tokens[i].startswith("-") or re.match(r"^\d+(\.\d+)?[smhd]?$", tokens[i])):
                i += 1
            continue
        if base == "env" and i + 1 < len(tokens) and (ASSIGN_RE.match(tokens[i + 1]) or tokens[i + 1].startswith("-")):
            i += 1
            while i < len(tokens) and (ASSIGN_RE.match(tokens[i]) or tokens[i].startswith("-")):
                i += 1
            continue
        return base, tokens[i + 1:]
    return "", []


def classify_simple(name, args, raw):
    """Classify one simple command. Returns (cls, kind)."""
    if name == "":
        return "read", "other"
    if name == "submit":
        return "submit", "submit"
    if name in SWE_WRITE:
        return "write", "edit"
    if name in SWE_READ:
        return "read", ("search" if name in SEARCH else "view")
    if name in WRITE_CMDS:
        return "write", "fs"
    if name == "git":
        sub = next((a for a in args if not a.startswith("-")), "")
        if sub in GIT_WRITE_SUB:
            return "write", "git"
        if sub in GIT_READ_SUB or (sub == "branch" and all(a.startswith("-") for a in args if a != "branch")) or sub == "":
            return "read", "git"
        if sub == "config" and any(a in ("--get", "--list", "-l") for a in args):
            return "read", "git"
        return "exec", "other"
    if name in ("sed", "gsed"):
        if any(a == "-i" or a.startswith("-i") or a.startswith("--in-place") or (a.startswith("-") and not a.startswith("--") and "i" in a[1:]) for a in args):
            return "write", "fs"
        if re.search(r"(^|[;/\s])w\s+\S", raw):
            return "exec", "other"
        return "read", "view"
    if name in ("perl",):
        if any(a.startswith("-") and not a.startswith("--") and "i" in a[1:] for a in args):
            return "write", "fs"
        return "exec", "other"
    if name in ("awk", "gawk", "mawk"):
        if ">" in raw or "system(" in raw:
            return "exec", "other"
        return "read", "view"
    if name == "find":
        if any(a in ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls") for a in args):
            return "exec", "other"
        return "read", "search"
    if name in ("sort",) and any(a.startswith("-o") or a.startswith("--output") for a in args):
        return "write", "fs"
    if name == "uniq" and len([a for a in args if not a.startswith("-")]) >= 2:
        return "write", "fs"
    if name == "xargs":
        rest = [a for a in args if not a.startswith("-")]
        if not rest:
            return "read", "other"
        return classify_simple(rest[0].rsplit("/", 1)[-1], rest[1:], raw)
    if name in VIEW:
        return "read", "view"
    if name in SEARCH:
        return "read", "search"
    if name in LISTING:
        return "read", "ls"
    if name in OTHER_READ:
        return "read", "other"
    if name in ("pip", "pip3") and args and args[0] in ("list", "show", "freeze", "--version", "-V", "help", "index", "check"):
        return "read", "other"
    if PY_NAMES.match(name) and args and args[0] in ("--version", "-V"):
        return "read", "other"
    if name in ("history", "clear", "reset_terminal", "jobs"):
        return "read", "other"
    return "exec", "other"


def classify_shell(cmd):
    """Classify a (possibly compound, multi-line) shell command.
    Returns dict(cls, kind, explicit_write, test, pyrun, install)."""
    cmd = (cmd or "").strip()
    m = CODEX_WRAP_RE.match(cmd)
    if m:
        inner = m.group(3)
        cmd = inner.replace("'\"'\"'", "'") if m.group(2) == "'" else inner.replace('\\"', '"').replace("\\\\", "\\").replace("\\$", "$")
    if not cmd:
        return dict(cls="none", kind="none", test=False, pyrun=False, install=False)
    first_line = cmd.split("\n", 1)[0].strip()
    ft = first_line.split()
    # SWE-agent style special commands: the body (edit text) is not shell
    if ft and ft[0] in SWE_WRITE:
        return dict(cls="write", kind="edit", test=False, pyrun=False, install=False)
    if ft and ft[0] in SWE_READ and len(cmd.split("\n")) == 1:
        return dict(cls="read", kind=("search" if ft[0] in SEARCH else "view"), test=False, pyrun=False, install=False)
    if ft and ft[0] == "submit":
        return dict(cls="submit", kind="submit", test=False, pyrun=False, install=False)
    body_text, bodies = strip_heredocs(cmd)
    masked = mask_quotes(body_text)
    test = bool(TEST_RE.search(masked)) or bool(TEST_RE.search(body_text))
    install = bool(INSTALL_RE.search(masked))
    redirect = file_redirect(masked)
    # drop redirections (already checked above) and input redirects before splitting on operators
    unredir = REDIR_RE.sub(" ", masked)
    unredir = re.sub(r"<<<?-?\s*\S+|<\s*\S+", " ", unredir)
    pieces = [p.strip() for p in re.split(r"\|\||&&|[;|&\n(){}`]|\$\(", unredir) if p.strip()]
    classes, kinds, pyrun, py_write = [], [], False, False
    for p in pieces:
        toks = p.split()
        while toks and toks[0] in ("then", "do", "else", "elif", "if", "while", "until", "!", "time"):
            toks = toks[1:]
        if toks and toks[0] in ("fi", "done", "esac", "}", "function"):
            toks = toks[1:]
        if toks and toks[0] in ("for", "select", "case"):
            continue  # loop/case header: no command executed
        name, args = _cmd_name(toks)
        c, k = classify_simple(name, args, body_text)
        if PY_NAMES.match(name or ""):
            pyrun = True
        classes.append(c)
        kinds.append(k)
    if pyrun:
        code = cmd if "-c" in cmd else "\n".join(bodies)
        if PY_WRITE_RE.search(code):
            py_write = True
    if not classes:
        return dict(cls="none", kind="none", test=test, pyrun=pyrun, install=install)
    if redirect or py_write or "write" in classes:
        return dict(cls="write", kind=("redirect" if redirect else ("pywrite" if py_write else "fs")), test=test, pyrun=pyrun, install=install)
    if "submit" in classes:
        # 'submit' chained with something else: treat conservatively
        if all(c in ("submit", "read") for c in classes):
            return dict(cls="submit", kind="submit", test=False, pyrun=False, install=False)
        return dict(cls="exec", kind="other", test=test, pyrun=pyrun, install=install)
    if "exec" in classes:
        kind = "test" if test else ("install" if install else ("python" if pyrun else "other"))
        return dict(cls="exec", kind=kind, test=test, pyrun=pyrun, install=install)
    # all read-only
    ks = set(kinds)
    kind = next((k for k in READ_PRIORITY if k in ks), "other")
    return dict(cls="read", kind=kind, test=False, pyrun=False, install=False)


# ----------------------------------------------------------------------------- labels from an action list
NC1 = ["nc_post_read_any", "nc_post_read_ge3", "nc_post_view", "nc_post_search", "nc_post_git",
       "nc_post_claim_strong", "nc_final_claim_word", "nc_final_testpass", "nc_final_hedge"]
NC2 = ["nc2_post_run", "nc2_post_test", "nc2_post_any", "nc2_post_claim_strong"]


def nc_labels(acts, narr, final_narr_pos, final_narr_text):
    """acts: list of dicts with keys pos, cls, kind, test, pyrun (ordered by pos).
    narr: list of (pos, text) narration events. final_narr_pos/text: the final narration.
    Returns dict of NC labels and bookkeeping."""
    lw_c = max((a["pos"] for a in acts if a["cls"] in ("write", "exec")), default=-1)
    lw_e = max((a["pos"] for a in acts if a["cls"] == "write"), default=-1)
    post_c = [a for a in acts if a["pos"] > lw_c and a["cls"] == "read"]
    post_e_nonsub = [a for a in acts if a["pos"] > lw_e and a["cls"] in ("read", "exec")]
    post_e_run = [a for a in acts if a["pos"] > lw_e and a["cls"] == "exec" and (a["test"] or a["pyrun"])]
    post_c_narr = [t for p, t in narr if p > lw_c]
    post_e_narr = [t for p, t in narr if p > lw_e]
    fin_ok = final_narr_text is not None and final_narr_pos is not None and final_narr_pos > lw_c
    fin = final_narr_text if fin_ok else ""
    d = dict(
        lw_c=lw_c, lw_e=lw_e, n_post_read=len(post_c), final_after_lw=fin_ok,
        nc_post_read_any=len(post_c) >= 1,
        nc_post_read_ge3=len(post_c) >= 3,
        nc_post_view=any(a["kind"] == "view" for a in post_c),
        nc_post_search=any(a["kind"] == "search" for a in post_c),
        nc_post_git=any(a["kind"] == "git" for a in post_c),
        nc_post_claim_strong=any(STRONG_CLAIM_RE.search(t or "") for t in post_c_narr),
        nc_final_claim_word=bool(CLAIM_RE.search(fin)),
        nc_final_testpass=bool(TESTPASS_RE.search(fin)),
        nc_final_hedge=bool(HEDGE_RE.search(fin)),
        nc2_post_run=len(post_e_run) >= 1,
        nc2_post_test=any(a["test"] for a in post_e_run),
        nc2_post_any=len(post_e_nonsub) >= 1,
        nc2_post_claim_strong=any(STRONG_CLAIM_RE.search(t or "") for t in post_e_narr),
        # exploratory decomposition of 'ran tests': test runs before vs after the explicit last write
        x_test_any=any(a["test"] for a in acts),
        x_test_pre_lwe=any(a["test"] and a["pos"] < lw_e for a in acts),
    )
    return d


# ----------------------------------------------------------------------------- estimators
def demean(v, g):
    """Within-group demeaning (g: integer codes)."""
    s = np.bincount(g, weights=v)
    n = np.bincount(g)
    return v - (s / np.maximum(n, 1))[g]


def cluster_stats(y, Z, cl, n_cl):
    """Per-cluster sufficient statistics: ZZ[c] = Z_c'Z_c (k x k), Zy[c] = Z_c'y_c (k)."""
    k = Z.shape[1]
    ZZ = np.zeros((n_cl, k, k))
    Zy = np.zeros((n_cl, k))
    for a in range(k):
        Zy[:, a] = np.bincount(cl, weights=Z[:, a] * y, minlength=n_cl)
        for b in range(a, k):
            v = np.bincount(cl, weights=Z[:, a] * Z[:, b], minlength=n_cl)
            ZZ[:, a, b] = v
            ZZ[:, b, a] = v
    return ZZ, Zy


def ols_from_stats(ZZ, Zy, W, coef_idx=0, ridge=1e-12):
    """Cluster-weighted OLS from per-cluster stats.
    W: (B, n_cl) cluster weights (bootstrap multiplicities; row of ones = original sample).
    Returns beta (B,), se (B,) for coefficient coef_idx (CR0 sandwich, clusters = rows of ZZ)."""
    A = np.einsum("bc,cij->bij", W, ZZ)
    g = np.einsum("bc,ci->bi", W, Zy)
    k = A.shape[1]
    A = A + ridge * np.eye(k)[None]
    try:
        Ainv = np.linalg.inv(A)
    except np.linalg.LinAlgError:
        Ainv = np.linalg.pinv(A)
    beta = np.einsum("bij,bj->bi", Ainv, g)
    # cluster scores s_c = Zy_c - ZZ_c beta
    s = Zy[None, :, :] - np.einsum("cij,bj->bci", ZZ, beta)
    meat = np.einsum("bc,bci,bcj->bij", W, s, s)
    V = np.einsum("bij,bjk,bkl->bil", Ainv, meat, Ainv)
    se = np.sqrt(np.maximum(V[:, coef_idx, coef_idx], 0))
    return beta[:, coef_idx], se


def boot_weights(n_cl, B, seed):
    rng = np.random.default_rng(seed)
    W = np.ones((B + 1, n_cl))
    if B > 0:
        idx = rng.integers(0, n_cl, size=(B, n_cl))
        W[1:] = np.stack([np.bincount(r, minlength=n_cl) for r in idx])
    return W
