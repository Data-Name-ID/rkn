#!/usr/bin/env python3
"""
ping_filter.py

Usage:
  python3 ping_filter.py input.txt output.txt

Reads each line from the input file, extracts an IP or hostname from the line,
pings it once (with a short timeout), and if reachable writes the original
line to the output file.

This script is intended for macOS/Linux where the `ping` binary is available.
"""
import re
import subprocess
import argparse
import sys
import logging


def extract_host(line: str) -> str | None:
    # Try IPv4 address first
    m = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", line)
    if m:
        return m.group(1)
    # try user@host pattern (e.g. vless://user@host:port)
    m = re.search(r"@([^:/\s]+)", line)
    if m:
        return m.group(1)
    # try scheme://host
    m = re.search(r"://([^:/\s]+)", line)
    if m:
        return m.group(1)
    return None


def ping(host: str, timeout: int = 3) -> bool:
    # Use the system ping; call with one echo request
    try:
        proc = subprocess.run(["ping", "-c", "1", host],
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,
                              timeout=timeout)
        return proc.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser(description="Filter lines by pinging host in each line")
    parser.add_argument("input", help="Input file with one entry per line")
    parser.add_argument("output", nargs="?", default="uotput.txt", help="Output file (default: uotput.txt)")
    parser.add_argument("--log", dest="logfile", default="ping_filter.log", help="Log file path (default: ping_filter.log)")
    parser.add_argument("--log-level", dest="log_level", default="INFO", choices=["DEBUG","INFO","WARNING","ERROR","CRITICAL"], help="Log level (default: INFO)")
    args = parser.parse_args()

    # Configure logging to file and console
    level = getattr(logging, args.log_level.upper(), logging.INFO)
    logger = logging.getLogger()
    logger.setLevel(level)
    fmt = logging.Formatter('%(asctime)s %(levelname)s: %(message)s')
    fh = logging.FileHandler(args.logfile, encoding='utf-8')
    fh.setLevel(level)
    fh.setFormatter(fmt)
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(level)
    ch.setFormatter(fmt)
    # avoid duplicate handlers if main called multiple times
    if not logger.handlers:
        logger.addHandler(fh)
        logger.addHandler(ch)

    try:
        with open(args.input, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except FileNotFoundError:
        logging.error("Input file not found: %s", args.input)
        sys.exit(2)

    total = 0
    saved = 0
    # Open output in append mode and write the host immediately on success
    with open(args.output, "a", encoding="utf-8", errors="replace") as out:
        for raw in lines:
            total += 1
            line = raw.rstrip("\n")
            host = extract_host(line)
            if not host:
                logging.debug("No host found in line %d: %s", total, line)
                continue
            logging.debug("Pinging host for line %d: %s", total, host)
            if ping(host):
                out.write(line + "\n")
                out.flush()
                saved += 1
                logging.info("Reachable and written: %s (line %d)", host, total)
            else:
                logging.warning("Unreachable: %s (line %d)", host, total)

    logging.info("Processed %d lines, wrote %d reachable lines to %s", total, saved, args.output)


if __name__ == "__main__":
    main()
