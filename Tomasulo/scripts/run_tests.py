#!/usr/bin/env python3
"""
Run test cases in test/test_suite against the Tomasulo simulator (Python simulator only).

Test layout (Von Neumann Architecture):
- <name>.hex   : unified memory hex file (instructions + data)
- <name>.elf   : ELF file (optional, for debugging)
- <name>.ans   : expected a0 value (decimal)
- <name>.asm   : disassembly for reference
- <name>.config.json : optional config with sim thresholds

Program termination: sb x0, -1(x0) (write byte 0 to 0xFFFFFFFF)

Usage:
    python Tomasulo/run_tests.py               # run all tests
    python Tomasulo/run_tests.py loop_sum max  # run selected tests
    python Tomasulo/run_tests.py --list        # list available tests
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Paths
SCRIPT_DIR = Path(__file__).resolve().parent
# Repository root is two levels up from this script directory
REPO_ROOT = SCRIPT_DIR.parent.parent
# Project root (Tomasulo) is the parent of this script dir
PROJ_ROOT = SCRIPT_DIR.parent
TEST_SUITE_DIR = REPO_ROOT / "test" / "test_suite"
# Use project-local src/workspace/main.py when invoking simulator
SRC_DIR = PROJ_ROOT / "src"
WORKSPACE_DIR = SRC_DIR / "workspace"
SIM_ENTRY = SRC_DIR / "main.py"

# 统一内存文件名
MEMORY_FILE = WORKSPACE_DIR / "memory.hex"
LOG_FILE = WORKSPACE_DIR / "log"

# Ensure workspace directory exists
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

# Patterns for extracting basic stats from simulator log
CYCLE_PATTERN = re.compile(r"Cycle @(\d+(?:\.\d+)?)")
FETCH_PATTERN = re.compile(r"fetcherimpl: fetch_pc=", re.IGNORECASE)
# 统一统计提交：匹配 commit: retire rob=... rd=... is_store=... value=...
COMMIT_PATTERN = re.compile(
    r"commit: retire rob=\d+\s+pc=0x[0-9a-fA-F]+\s+rd=(\d+)\s+is_store=\d+\s+value=0x([0-9a-fA-F]+)",
    re.IGNORECASE,
)
# 分支预测统计 - 现在在 commit 阶段统计
# 匹配: commit: is_branch=1 is_jalr=0 predicted=... actual=... mispred=...
BRANCH_PATTERN = re.compile(r"commit: is_branch=1\s+is_jalr=0")
# 匹配: commit: is_branch=1 is_jalr=0 ... mispred=1
MISPRED_PATTERN = re.compile(r"commit: is_branch=1\s+is_jalr=0\s+predicted=\d+\s+actual=\d+\s+mispred=1")
# Verilator 统计信息：匹配 ** TESTS=1 PASS=1 ... SIM_TIME REAL_TIME RATIO **
# 格式: ** TESTS=1 PASS=1 FAIL=0 SKIP=0             256000.00           0.70     367154.36  **
VERILATOR_STATS_PATTERN = re.compile(
    r"\*\*\s+TESTS=\d+\s+PASS=\d+\s+FAIL=\d+\s+SKIP=\d+\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+\*\*"
)


def discover_tests():
    """Return a sorted list of available test names."""
    tests = []
    if TEST_SUITE_DIR.exists():
        for entry in sorted(TEST_SUITE_DIR.iterdir()):
            if entry.is_dir():
                name = entry.name
                # 优先使用 .hex 文件，回退到 .exe 文件
                hex_file = entry / f"{name}.hex"
                exe_file = entry / f"{name}.exe"
                elf_file = entry / f"{name}.elf"
                ans_file = entry / f"{name}.ans"
                if (hex_file.exists() or exe_file.exists() or elf_file.exists()) and ans_file.exists():
                    tests.append(name)
    # Also accept flat layout under test/: <name>.hex or <name>.exe + <name>.ans
    TEST_DIR = REPO_ROOT / "test"
    if TEST_DIR.exists():
        for hex_file in sorted(TEST_DIR.glob("*.hex")):
            name = hex_file.stem
            ans = TEST_DIR / f"{name}.ans"
            if ans.exists() and name not in tests:
                tests.append(name)
        for exe in sorted(TEST_DIR.glob("*.exe")):
            name = exe.stem
            ans = TEST_DIR / f"{name}.ans"
            if ans.exists() and name not in tests:
                tests.append(name)
    return tests


def get_test_files(name: str) -> dict:
    """Return paths to the files for a given test name."""
    base = TEST_SUITE_DIR / name
    return {
        "hex": base / f"{name}.hex",    # 统一内存 hex 文件 (优先)
        "exe": base / f"{name}.exe",    # 旧格式的指令文件 (向后兼容)
        "data": base / f"{name}.data",  # 旧格式的数据文件 (向后兼容)
        "elf": base / f"{name}.elf",    # ELF 文件 (可选)
        "ans": base / f"{name}.ans",
        "asm": base / f"{name}.asm",
        "config": base / f"{name}.config.json",
    }


def read_config(config_file: Path) -> dict:
    """Load optional config file; fall back to defaults."""
    default = {
        "memory": {},  # 统一内存，不需要 data_base
        "simulator": {"sim_threshold": 10000, "idle_threshold": 5000},
    }
    if config_file.exists():
        try:
            with config_file.open() as f:
                loaded = json.load(f)
            # Shallow-merge with defaults
            for section, values in default.items():
                if section in loaded and isinstance(loaded[section], dict):
                    merged = values.copy()
                    merged.update(loaded[section])
                    loaded[section] = merged
                else:
                    loaded[section] = values
            return loaded
        except json.JSONDecodeError:
            pass
    return default


def read_expected(ans_file: Path):
    """Read expected a0 value (int) from .ans file."""
    if ans_file.exists():
        content = ans_file.read_text().strip()
        if content:
            try:
                return int(content)
            except ValueError:
                return None
    return None


def extract_stats(log_text: str) -> dict:
    """Extract simple stats from simulator log."""
    cycles = [float(c) for c in CYCLE_PATTERN.findall(log_text)]
    commits = COMMIT_PATTERN.findall(log_text)
    fetches = FETCH_PATTERN.findall(log_text)
    branches = BRANCH_PATTERN.findall(log_text)
    mispreds = MISPRED_PATTERN.findall(log_text)
    stats = {
        "cycles": int(cycles[-1]) if cycles else 0,
        "commits": len(commits),
        "fetches": len(fetches),
        "branches": len(branches),
        "mispreds": len(mispreds),
    }
    return stats


def extract_a0(log_text: str):
    """Extract the last committed a0 (x10) value from log."""
    a0_vals = []
    for rd_str, val_str in COMMIT_PATTERN.findall(log_text):
        try:
            rd = int(rd_str, 0)
            if rd == 10:
                a0_vals.append(int(val_str, 16))
        except ValueError:
            continue
    return a0_vals[-1] if a0_vals else None


def run_test(name: str, sim_threshold: int = None, idle_threshold: int = None, verbose: bool = False, use_verilator: bool = False):
    """Run one test; returns (ok, message, stats)."""
    files = get_test_files(name)
    stats = {"cycles": 0, "commits": 0, "fetches": 0, "branches": 0, "mispreds": 0, "sim_time": 0.0, "veri_time": 0.0, "veri_cycles": 0}

    # 读取配置（需要提前读取以获取 data_base）
    config = read_config(files["config"])
    data_base = config.get("memory", {}).get("data_base", 0x2000)  # 默认 0x2000
    data_base_words = data_base // 4  # 转换为字地址

    # 查找内存文件：优先 .hex，然后 .exe + .data，最后 .elf
    memory_src = None
    if files["hex"].exists():
        memory_src = files["hex"]
    elif files["exe"].exists():
        # 旧格式：合并 .exe 和 .data 文件到统一内存
        # 读取指令
        exe_lines = files["exe"].read_text().strip().split('\n')
        # 创建统一内存（足够大以容纳指令和数据）
        memory_lines = ['00000000'] * (data_base_words + 1024)  # 预留空间
        # 填入指令（从地址 0 开始）
        for i, line in enumerate(exe_lines):
            if i < len(memory_lines):
                memory_lines[i] = line.strip()
        # 填入数据（从 data_base 开始）
        if files["data"].exists():
            data_lines = files["data"].read_text().strip().split('\n')
            for i, line in enumerate(data_lines):
                idx = data_base_words + i
                if idx < len(memory_lines):
                    memory_lines[idx] = line.strip()
        # 写入临时内存文件
        MEMORY_FILE.write_text('\n'.join(memory_lines))
        memory_src = MEMORY_FILE  # 已经直接写入目标
    elif files["elf"].exists():
        # 从 ELF 生成 hex
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as tmp:
            tmp_bin = tmp.name
        try:
            subprocess.run(
                ["riscv64-unknown-elf-objcopy", "-O", "binary", str(files["elf"]), tmp_bin],
                check=True, capture_output=True
            )
            # 读取二进制并转换为 hex
            with open(tmp_bin, 'rb') as f:
                data = f.read()
            # 填充到 4 字节对齐
            while len(data) % 4 != 0:
                data += b'\x00'
            hex_lines = []
            for i in range(0, len(data), 4):
                word = int.from_bytes(data[i:i+4], 'little')
                hex_lines.append(f"{word:08x}")
            memory_src = files["hex"]  # 临时写入
            memory_src.write_text('\n'.join(hex_lines))
        except Exception as e:
            return False, f"failed to convert ELF: {e}", stats
        finally:
            import os
            if os.path.exists(tmp_bin):
                os.remove(tmp_bin)
    
    if memory_src is None:
        return False, f"missing {name}.hex or {name}.exe or {name}.elf", stats
    if not files["ans"].exists():
        return False, f"missing {name}.ans", stats

    # config 已经在前面读取过了
    if sim_threshold is None:
        sim_threshold = config.get("simulator", {}).get("sim_threshold", 10000)
    if idle_threshold is None:
        idle_threshold = config.get("simulator", {}).get("idle_threshold", 5000)

    expected = read_expected(files["ans"])
    if expected is None:
        return False, f"cannot parse expected value from {name}.ans", stats

    # 将内存文件复制到工作区（如果还没复制的话）
    if memory_src != MEMORY_FILE:
        shutil.copyfile(memory_src, MEMORY_FILE)
    if LOG_FILE.exists():
        LOG_FILE.unlink()

    cmd = [
        sys.executable,
        str(SIM_ENTRY),
        "--sim-threshold",
        str(sim_threshold),
        "--idle-threshold",
        str(idle_threshold),
    ]
    if not use_verilator:
        cmd.append("--no-verilator")
    
    start_time = time.time()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=240,
            cwd=str(REPO_ROOT),
        )
    except subprocess.TimeoutExpired:
        return False, "timeout (240s)", stats
    
    total_time = time.time() - start_time

    if proc.returncode != 0:
        if verbose:
            print(f"[{name}] simulator stderr (truncated):\n{proc.stderr[-800:]}")
        return False, f"simulator error (exit {proc.returncode})", stats

    log_text = LOG_FILE.read_text() if LOG_FILE.exists() else proc.stdout
    stats = extract_stats(log_text)
    stats["sim_time"] = total_time
    a0_val = extract_a0(log_text)
    if a0_val is None:
        if verbose:
            print(f"[{name}] log tail:\n{log_text[-800:]}")
        return False, "no a0 writeback found", stats

    # If Verilator was requested, validate verilator_log as well
    if use_verilator:
        veri_log = WORKSPACE_DIR / "verilator_log"
        if veri_log.exists():
            veri_text = veri_log.read_text()
            veri_a0 = extract_a0(veri_text)
            veri_stats = extract_stats(veri_text)
            stats["veri_cycles"] = veri_stats.get("cycles", 0)
            stats["veri_branches"] = veri_stats.get("branches", 0)
            stats["veri_mispreds"] = veri_stats.get("mispreds", 0)
            # 从 verilator_log 末尾提取 Verilator 自带的统计信息
            # 格式: ** TESTS=1 PASS=1 FAIL=0 SKIP=0  SIM_TIME  REAL_TIME  RATIO **
            veri_stats_match = VERILATOR_STATS_PATTERN.search(veri_text)
            if veri_stats_match:
                stats["veri_sim_ns"] = float(veri_stats_match.group(1))  # SIM TIME (ns)
                stats["veri_real_s"] = float(veri_stats_match.group(2))  # REAL TIME (s)
                stats["veri_ratio"] = float(veri_stats_match.group(3))   # RATIO (ns/s)
        else:
            veri_a0 = None
            veri_stats = {}

        if veri_a0 is None:
            if verbose and veri_log.exists():
                print(f"[{name}] verilator log tail:\n{veri_text[-800:]}")
            return False, "verilator: no a0 writeback found", stats

        if a0_val != expected:
            return False, f"sim a0 mismatch: got {a0_val}, expected {expected}", stats
        if veri_a0 != expected:
            return False, f"verilator a0 mismatch: got {veri_a0}, expected {expected}", stats

        msg = f"sim a0={a0_val}, verilator a0={veri_a0} (expected {expected})"
        return True, msg, stats

    # Default: only validate simulator (SIM)
    if a0_val != expected:
        return False, f"a0 mismatch: got {a0_val}, expected {expected}", stats

    msg = f"a0={a0_val} (expected {expected})"
    return True, msg, stats


def main():
    parser = argparse.ArgumentParser(description="Run Tomasulo simulator tests (simulator only)")
    parser.add_argument("tests", nargs="*", help="tests to run (default: all)")
    parser.add_argument("--list", action="store_true", help="list available tests")
    parser.add_argument("--sim-threshold", type=int, default=None, help="override sim threshold")
    parser.add_argument("--idle-threshold", type=int, default=None, help="override idle threshold")
    parser.add_argument("-v", "--verilator", action="store_true", help="enable Verilator run (default: only run Python sim)")
    parser.add_argument("--verbose", action="store_true", help="show log tail on failure")
    parser.add_argument("--no-report", action="store_true", help="skip writing report file")
    args = parser.parse_args()

    available = discover_tests()
    if args.list:
        print("Available tests:")
        for t in available:
            print(f"  {t}")
        return

    targets = args.tests or available
    if not targets:
        print("No tests found under test/test_suite")
        return

    print(f"Running {len(targets)} test(s) with Tomasulo simulator...\n")
    
    if args.verilator:
        header = f"{'Test':<14} {'St':<4} {'Cyc':>7} {'VCyc':>7} {'Instr':>6} {'Br':>5} {'Mis':>4} {'Acc%':>5} {'VeriTime':>8} {'Ratio':>10} Message"
    else:
        header = f"{'Test Name':<16} {'Status':<6} {'Cycles':>8} {'Instrs':>8} {'Branch':>7} {'Misprd':>7} {'Acc%':>6} {'Time':>7} Message"
    separator = "-" * len(header)
    print(header)
    print(separator)

    report_lines = [header, separator]
    passed = 0
    total_time = 0.0
    total_veri_time = 0.0
    for name in targets:
        ok, msg, stats = run_test(
            name,
            sim_threshold=args.sim_threshold,
            idle_threshold=args.idle_threshold,
            verbose=args.verbose,
            use_verilator=args.verilator,
        )
        status = "PASS" if ok else "FAIL"
        # 计算预测正确率（使用 verilator 的统计）
        if args.verilator:
            branches = stats.get('veri_branches', 0)
            mispreds = stats.get('veri_mispreds', 0)
        else:
            branches = stats.get('branches', 0)
            mispreds = stats.get('mispreds', 0)
        commits = stats.get('commits', 0)
        sim_time = stats.get('sim_time', 0.0)
        total_time += sim_time
        
        if branches > 0:
            accuracy = (branches - mispreds) / branches * 100
            acc_str = f"{accuracy:.1f}"
        else:
            acc_str = "N/A"
        
        if args.verilator:
            veri_cycles = stats.get('veri_cycles', 0)
            veri_real_s = stats.get('veri_real_s', 0.0)
            veri_ratio = stats.get('veri_ratio', 0.0)
            total_veri_time += veri_real_s
            veri_time_str = f"{veri_real_s:.2f}s"
            ratio_str = f"{veri_ratio:.0f}" if veri_ratio > 0 else "N/A"
            line = f"{name:<14} {status:<4} {stats['cycles']:>7} {veri_cycles:>7} {commits:>6} {branches:>5} {mispreds:>4} {acc_str:>5} {veri_time_str:>8} {ratio_str:>10} {msg}"
        else:
            time_str = f"{sim_time:.2f}s"
            line = f"{name:<16} {status:<6} {stats['cycles']:>8} {commits:>8} {branches:>7} {mispreds:>7} {acc_str:>6} {time_str:>7} {msg}"
        print(line)
        report_lines.append(line)
        passed += int(ok)

    if args.verilator:
        summary = f"\nSummary: {passed}/{len(targets)} passed, {len(targets) - passed} failed, verilator time: {total_veri_time:.2f}s, total time: {total_time:.2f}s"
    else:
        summary = f"\nSummary: {passed}/{len(targets)} passed, {len(targets) - passed} failed, total time: {total_time:.2f}s"
    print(summary)
    report_lines.append(summary)

    if not args.no_report:
        report_file = REPO_ROOT / "test" / "test_report_tomasulo"
        report_file.write_text("\n".join(report_lines) + "\n")
        print(f"Report saved to: {report_file}")

    if passed != len(targets):
        sys.exit(1)


if __name__ == "__main__":
    main()
