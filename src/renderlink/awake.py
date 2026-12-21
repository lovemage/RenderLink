"""Release Windows idle-sleep requests on normal exit and on SSH disconnect."""

import base64
import ctypes
import subprocess
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from contextlib import contextmanager

from .transport import ssh_environment

# Over SSH, PowerShell itself reads stdin, so [Console]::ReadLine() never returns and the process stays
# behind on the worker. $input ends on the line sent at exit and when the connection drops.
HOLD = r"""
$ErrorActionPreference='Stop'
Add-Type -Namespace RL -Name Power -MemberDefinition '
[System.Runtime.InteropServices.DllImport("kernel32.dll")]
public static extern uint SetThreadExecutionState(uint state);'
if (![RL.Power]::SetThreadExecutionState(2147483649)) { throw 'Power request denied' }
try {
    [Console]::WriteLine('awake')
    [Console]::Out.Flush()
    foreach ($line in $input) { break }
} finally { [void][RL.Power]::SetThreadExecutionState(2147483648) }
"""


@contextmanager
def awake(worker=None):
    set_state = ctypes.windll.kernel32.SetThreadExecutionState
    if not set_state(0x80000001):
        raise RuntimeError("Local power request denied")
    connection = None
    try:
        if worker:
            payload = base64.b64encode(HOLD.encode("utf-16le")).decode()
            connection = subprocess.Popen(
                [
                    "ssh",
                    "-T",
                    *worker.options,
                    "-o",
                    "ServerAliveInterval=15",
                    "-o",
                    "ServerAliveCountMax=3",
                    worker.dest,
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-EncodedCommand",
                    payload,
                ],
                env=ssh_environment(),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    line = pool.submit(connection.stdout.readline).result(25)
                except FutureTimeout:
                    connection.kill()
                    raise RuntimeError("Worker power request timed out")
            if line.strip() != b"awake":
                raise RuntimeError("Worker power request failed")
        yield
    finally:
        set_state(0x80000000)
        if connection:
            try:
                connection.communicate(b"done\n", timeout=6)
            except subprocess.TimeoutExpired:
                connection.kill()
                connection.communicate()
