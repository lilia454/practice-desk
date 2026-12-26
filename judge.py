"""Local Windows runner for code explicitly launched by the current user."""
import locale
import msvcrt
import os
import shutil
import subprocess
import tempfile
import time
from functools import lru_cache
from pathlib import Path

import win32api
import win32con
import win32event
import win32job
import win32process


class JudgeError(Exception):
    pass


def decode(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode(locale.getpreferredencoding(False), errors="replace")


def execute(command, folder, data, seconds, cancelled, env=None, compiling=False):
    job = win32job.CreateJobObject(None, "")
    process = thread = None
    try:
        limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
        limits["BasicLimitInformation"]["LimitFlags"] = (
            win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | win32job.JOB_OBJECT_LIMIT_JOB_MEMORY)
        limits["JobMemoryLimit"] = (2048 if compiling else 256) * 1024**2
        win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
        infile, outfile, errfile = [folder / name for name in ("stdin.txt", "stdout.txt", "stderr.txt")]
        infile.write_bytes(data.encode("utf-8"))
        with infile.open("rb") as src, outfile.open("wb") as out, errfile.open("wb") as err:
            handles = [msvcrt.get_osfhandle(f.fileno()) for f in (src, out, err)]
            startup = win32process.STARTUPINFO()
            startup.dwFlags = win32con.STARTF_USESTDHANDLES
            startup.hStdInput, startup.hStdOutput, startup.hStdError = handles
            try:
                for handle in handles:
                    os.set_handle_inheritable(handle, True)
                process, thread, _, _ = win32process.CreateProcess(
                    str(command[0]), subprocess.list2cmdline(list(map(str, command))), None, None, True,
                    subprocess.CREATE_NO_WINDOW | win32con.CREATE_SUSPENDED,
                    env, str(folder), startup)
            finally:
                for handle in handles:
                    os.set_handle_inheritable(handle, False)
            win32job.AssignProcessToJobObject(job, process)
            start = time.monotonic()
            win32process.ResumeThread(thread)
            while True:
                done = win32event.WaitForSingleObject(process, 15) == win32event.WAIT_OBJECT_0
                if cancelled.is_set():
                    raise JudgeError("已停止")
                if outfile.stat().st_size + errfile.stat().st_size > 256 * 1024:
                    raise JudgeError("输出超限（256 KiB）")
                if done:
                    break
                if time.monotonic() - start > seconds:
                    raise JudgeError(f"超时（上限 {seconds} 秒）")
            code = win32process.GetExitCodeProcess(process)
            elapsed = round((time.monotonic() - start) * 1000)
            win32job.TerminateJobObject(job, 1)
        return code, decode(outfile.read_bytes()), decode(errfile.read_bytes()), elapsed
    finally:
        if process is not None:
            if win32event.WaitForSingleObject(process, 0) != win32event.WAIT_OBJECT_0:
                win32api.TerminateProcess(process, 1)
            win32job.TerminateJobObject(job, 1)
            win32event.WaitForSingleObject(process, 2000)
            process.Close()
        if thread is not None:
            thread.Close()
        job.Close()


@lru_cache(maxsize=1)
def msvc():
    if shutil.which("cl") and os.environ.get("INCLUDE"):
        return shutil.which("cl"), dict(os.environ)
    locator = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not locator.is_file():
        return None, None
    directory = subprocess.check_output(
        [str(locator), "-latest", "-prerelease", "-products", "*", "-requires",
         "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath", "-utf8"],
        creationflags=subprocess.CREATE_NO_WINDOW, timeout=10).decode("utf-8-sig").strip()
    script = Path(directory) / "VC/Auxiliary/Build/vcvars64.bat"
    if not directory or not script.is_file():
        return None, None
    # Keep cmd input constant. The installer path is supplied as environment data.
    env = dict(os.environ, PRACTICE_VCVARS=str(script))
    result = subprocess.run(
        'cmd.exe /d /u /c call "%PRACTICE_VCVARS%" >nul && set', env=env,
        capture_output=True, timeout=35, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        return None, None
    values = dict(line.split("=", 1) for line in result.stdout.decode("utf-16le").splitlines()
                  if "=" in line and not line.startswith("="))
    path = next((v for k, v in values.items() if k.upper() == "PATH"), "")
    return shutil.which("cl.exe", path=path), values


def commands(language, source, folder):
    if language == "python":
        exe = shutil.which("python.exe")
        prefix = [exe] if exe and "windowsapps" not in exe.lower() else []
        if not prefix and shutil.which("py.exe"):
            prefix = [shutil.which("py.exe"), "-3"]
        if not prefix:
            raise JudgeError("未找到 Python 3。请安装 Python 并启用 PATH 或 py 启动器，然后重开软件。")
        prefix += ["-I", "-X", "utf8"]
        return prefix + ["-m", "py_compile", str(source)], prefix + [str(source)], None
    compiler = shutil.which("gcc.exe" if language == "c" else "g++.exe")
    exe = folder / "solution.exe"
    if compiler:
        std = "-std=c17" if language == "c" else "-std=c++17"
        return [compiler, std, "-O2", str(source), "-o", str(exe)], [str(exe)], None
    compiler, env = msvc()
    if not compiler:
        raise JudgeError("未找到 C/C++ 编译器。请安装 Visual Studio C++ 桌面开发工具或将 MinGW-w64 加入 PATH，然后重开软件。")
    flags = ["/std:c17"] if language == "c" else ["/std:c++17", "/EHsc"]
    return [compiler, "/nologo", "/utf-8", "/O2", *flags, str(source), "/Fe:" + str(exe)], [str(exe)], env


def judge(language, code, cases, submit, cancelled, progress):
    if not code.strip():
        return "请先写代码", "", None
    with tempfile.TemporaryDirectory(prefix="practice-") as directory:
        folder = Path(directory)
        source = folder / ("solution." + {"cpp":"cpp", "c":"c", "python":"py"}[language])
        source.write_text(code, encoding="utf-8")
        progress("正在检查 Python 语法…" if language == "python" else "正在编译…")
        build, launch, env = commands(language, source, folder)
        rc, output, error, _ = execute(build, folder, "", 45, cancelled, env, compiling=True)
        if rc:
            return "编译或语法错误", (error + "\n" + output).strip(), None
        for index, case in enumerate(cases, 1):
            progress(f"正在运行 {index}/{len(cases)}…")
            try:
                rc, output, error, elapsed = execute(launch, folder, case["input"], 3, cancelled, env)
            except JudgeError as exc:
                return str(exc), f"用例 {index}\n输入\n{case['input']}", case["input"]
            if rc:
                return "运行错误", f"用例 {index} · 退出码 {rc}\n输入\n{case['input']}\n错误信息\n{error or '（无）'}", case["input"]
            if not submit:
                detail = output or "（没有标准输出）"
                if error:
                    detail += "\n\n标准错误\n" + error
                return f"运行完成 · {elapsed} ms", detail, None
            if output.split() != case["output"].split():
                return (f"答案错误 · 已通过 {index-1}/{len(cases)}",
                        f"用例 {index}\n输入\n{case['input']}\n预期输出\n{case['output']}\n实际输出\n{output or '（无）'}",
                        case["input"])
        return f"全部通过 · {len(cases)}/{len(cases)}", "当前题库的全部测试用例均已通过。", None
