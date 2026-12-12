// Pi on macOS. Keep the original command visible to security hooks and Pi.
// The built-in shell backend starts a separate process group per invocation.
import { createBashToolDefinition, type ExtensionAPI } from "@earendil-works/pi-coding-agent";

const limitMiB = 2048;
const supervisor = String.raw`
import os, sys, signal, subprocess, ctypes as C, struct
lib = C.CDLL(None, use_errno=True)
limit = int(sys.argv[1])
root = os.getpid()
if root != os.getpgrp():
    sys.exit("Pi memory guard requires an isolated command group")
def children(pid):
    ids = (C.c_int * 4096)()
    count = lib.proc_listchildpids(pid, ids, C.sizeof(ids))
    return ids[:max(0, count)]
def footprint(pid):
    # Darwin rusage_info_v2: UUID and seven uint64 fields precede ri_phys_footprint.
    buf = C.create_string_buffer(1024)
    if lib.proc_pid_rusage(pid, 2, buf):
        return 0
    return struct.unpack_from("Q", buf, 72)[0]
if not footprint(root):
    sys.exit("Pi memory guard unavailable")
proc = subprocess.Popen([sys.argv[2], "-c", sys.argv[3]])
while True:
    pending = children(root)
    seen = set()
    used = 0
    while pending:
        pid = pending.pop()
        if pid in seen or pid <= 1 or pid == root:
            continue
        seen.add(pid)
        used += footprint(pid)
        pending.extend(children(pid))
    if used > limit * 1048576:
        print("Pi: command exceeded memory limit of %d MiB (%d MiB including subprocesses). Reduce memory usage before retrying." % (limit, used // 1048576), file=sys.stderr, flush=True)
        for pid in seen:
            try:
                if os.getpgid(pid) != root and os.getsid(pid) == root:
                    os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        os.killpg(root, signal.SIGKILL)
    try:
        code = proc.wait(timeout=0.075)
        sys.exit(code if code >= 0 else 128-code)
    except subprocess.TimeoutExpired:
        pass
`;
function quote(value: string) { return "'" + value.replaceAll("'", "'\\''") + "'"; }
export default function (pi: ExtensionAPI) {
  if (process.platform !== "darwin") return;
  pi.registerTool(createBashToolDefinition(process.cwd(), {
    spawnHook: ctx => ({
      ...ctx,
      command: 'exec /opt/homebrew/bin/python3 -I -S -c ' + quote(supervisor)
        + ' ' + limitMiB + ' "$BASH" ' + quote(ctx.command)
    })
  }));
}
